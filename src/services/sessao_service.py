"""Credenciais, expiração e limites das sessões do chatbot."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import hmac
import secrets
from uuid import UUID, uuid4
from src.config.db import get_db
from src.config.env import settings
from src.repositories import sessoes_repository as repo
from src.utils.app_error import AppError

ATIVOS = ('iniciada', 'em_triagem', 'aguardando_dados')


# Calcula um HMAC do IP para evitar armazená-lo diretamente na sessão.
def hash_ip(ip):
    # HMAC impede correlacionar diretamente o IP a partir de um hash sem chave.
    return hmac.new(settings.jwt_secret.encode(), ip.encode(), hashlib.sha256).hexdigest()


# Calcula o hash usado para conferir o token sem armazená-lo em texto puro.
def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


# Converte uma data para o formato ISO UTC terminado em Z.
def iso(data):
    return data.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


# Aplica limites por IP, cria token e registra a sessão com prazo limitado.
def criar(ip):
    ip_hash = hash_ip(ip)
    token = secrets.token_urlsafe(32)
    identificador = uuid4()
    with get_db() as conn:
        repo.limpar(conn, settings.chat_retencao_metadados_dias)
        # Serializa o teste de limites e a criação de sessões para o mesmo IP.
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (ip_hash,))
        contagens = conn.execute("""SELECT COUNT(*) FILTER (WHERE criado_em > NOW()-INTERVAL '1 hour') AS recentes,
            COUNT(*) FILTER (WHERE estado IN ('iniciada','em_triagem','aguardando_dados')) AS ativas
            FROM chat_sessoes WHERE ip_hash=%s""", (ip_hash,)).fetchone()
        if contagens['recentes'] >= settings.chat_sessoes_por_ip_hora or contagens['ativas'] >= settings.chat_sessoes_ativas_por_ip:
            raise AppError('Limite de sessões atingido.', 429, 'LIMITE_ATINGIDO')
        sessao = repo.criar(conn, identificador, hash_token(token), ip_hash,
                            min(settings.chat_sessao_ttl_minutos, settings.chat_sessao_max_minutos))
        conn.commit()
    return {'sessao_id': str(identificador), 'token': token, 'estado': sessao['estado'],
            'mensagem': settings.chat_saudacao, 'origem': 'sistema',
            'mensagens_restantes': settings.chat_max_mensagens_cliente, 'expira_em': iso(sessao['expira_em'])}


# Autentica o token, confere expiração e bloqueia a linha da sessão.
@contextmanager
def sessao_bloqueada(identificador, token):
    """Autentica e bloqueia uma linha; erros de credencial têm a mesma resposta."""
    try:
        uid = UUID(str(identificador))
    except (ValueError, TypeError):
        uid = uuid4()
    with get_db() as conn:
        sessao = repo.obter_bloqueada(conn, uid)
        recebido = hash_token(token or '')
        esperado = sessao['token_hash'] if sessao else '0' * 64
        if not hmac.compare_digest(recebido, esperado) or not sessao:
            raise AppError('Sessão não encontrada.', 404, 'NAO_ENCONTRADO')
        if sessao['estado'] in ATIVOS and sessao['expira_em'] <= datetime.now(timezone.utc):
            conn.execute("UPDATE chat_sessoes SET estado='expirada',contexto='{}'::jsonb,atualizado_em=NOW() WHERE id=%s", (uid,))
            conn.commit()
            raise AppError('Sessão expirada.', 410, 'SESSAO_EXPIRADA')
        if sessao['estado'] == 'expirada':
            raise AppError('Sessão expirada.', 410, 'SESSAO_EXPIRADA')
        yield conn, sessao


# Retorna estado e dados coletados, sem revelar o histórico.
def status(identificador, token):
    with sessao_bloqueada(identificador, token) as (conn, sessao):
        estado = sessao['estado']
        dados = dict(sessao['contexto'].get('dados', {}))
        dados['medidas_informadas'] = {k:dados.pop(k, None) for k in ('largura_cm','comprimento_cm','altura_cm')}
        return {'sessao_id': str(sessao['id']), 'estado': estado,
                'mensagens_restantes': max(0, settings.chat_max_mensagens_cliente - sessao['mensagens_cliente']),
                'acao': 'solicitar_contato' if estado == 'aguardando_dados' else 'continuar',
                'expira_em': iso(sessao['expira_em']),
                'informacoes_coletadas': dados}


# Reserva uma vaga, executa o turno e grava o contexto sob bloqueio.
def enviar_mensagem(identificador, token, conteudo):
    from src.services.chat_service import turno
    with sessao_bloqueada(identificador, token) as (conn, sessao):
        if sessao['estado'] not in ATIVOS:
            raise AppError('A sessão não aceita mensagens.', 409, 'ESTADO_INVALIDO')
        # O bloqueio de linha serializa turnos e impede que duas requisições
        # consumam a mesma vaga ou sobrescrevam o contexto uma da outra.
        reservada = repo.reservar(conn, sessao['id'], settings.chat_max_mensagens_cliente,
                                 settings.chat_sessao_ttl_minutos, settings.chat_sessao_max_minutos)
        if not reservada:
            raise AppError('Limite de mensagens atingido.', 429, 'LIMITE_ATINGIDO')
        contexto = reservada['contexto']
        contexto.setdefault('mensagens', []).append({'role': 'user', 'content': conteudo})
        restantes = settings.chat_max_mensagens_cliente - reservada['mensagens_cliente']
        resposta = turno(contexto, restantes)
        # Avisos do sistema não são apresentados ao modelo como respostas da IA.
        if resposta['origem'] == 'ia':
            contexto['mensagens'].append({'role': 'assistant', 'content': resposta['mensagem']})
        estado = 'aguardando_dados' if resposta['acao'] == 'solicitar_contato' else 'em_triagem'
        atualizada = repo.salvar_contexto(conn, sessao['id'], contexto, estado)
        conn.commit()
        return {'sessao_id': str(sessao['id']), 'estado': estado, **resposta,
                'mensagens_restantes': restantes, 'expira_em': iso(atualizada['expira_em'])}


# Descarta o contexto ou cria solicitação e relatório em uma transação.
def finalizar(identificador, token, dados):
    from src.services.chat_service import preparar_resumo_local
    from src.services.relatorio_service import montar_relatorio
    from src.repositories.solicitacoes_repository import criar_na_conexao
    with sessao_bloqueada(identificador, token) as (conn, sessao):
        if sessao['estado'] == 'iniciada' and not dados.descartar:
            raise AppError('Envie uma mensagem antes de finalizar.', 400, 'VALIDACAO')
        if sessao['estado'] not in ('em_triagem', 'aguardando_dados'):
            raise AppError('A sessão não pode ser finalizada.', 409, 'ESTADO_INVALIDO')
        if dados.descartar:
            conn.execute("UPDATE chat_sessoes SET estado='finalizada',contexto='{}'::jsonb,atualizado_em=NOW() WHERE id=%s", (sessao['id'],))
            conn.commit()
            return 200, {'estado':'finalizada'}
        if sessao['mensagens_cliente'] < 1:
            raise AppError('Envie uma mensagem antes de finalizar.', 400, 'VALIDACAO')
        preparar_resumo_local(sessao['contexto'])
        tipo, relatorio = montar_relatorio(sessao['contexto'])
        resultado = criar_na_conexao(conn, {'nome_cliente':dados.nome_cliente, 'telefone':dados.telefone,
                                            'relatorio':relatorio}, tipo=tipo)
        conn.execute("UPDATE chat_sessoes SET estado='encaminhada',contexto='{}'::jsonb,solicitacao_id=%s,atualizado_em=NOW() WHERE id=%s", (resultado['id'],sessao['id']))
        conn.commit()
        return 201, resultado
