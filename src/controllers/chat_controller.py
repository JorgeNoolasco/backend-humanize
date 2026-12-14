"""Adapta o chat v0.1 para o mesmo motor usado pelas sessões v0.2."""
from src.config.env import settings
from src.services import chat_service, relatorio_service
from src.utils.app_error import AppError
from src.services import sessao_service


def criar_sessao(ip):
    return sessao_service.criar(ip)


def status_sessao(identificador, token):
    return sessao_service.status(identificador, token)


def mensagem_sessao(identificador, token, conteudo):
    return sessao_service.enviar_mensagem(identificador, token, conteudo)


def finalizar_sessao(identificador, token, dados):
    return sessao_service.finalizar(identificador, token, dados)


def conversar(payload):
    historico = payload.historico
    n = sum(item.remetente == 'cliente' for item in historico)
    if n > settings.chat_max_mensagens_cliente:
        raise AppError('Limite de mensagens atingido.', 429, 'LIMITE_ATINGIDO')
    if historico[-1].remetente != 'cliente':
        raise AppError('A última mensagem deve ser do cliente.', 400, 'VALIDACAO')
    contexto = {'mensagens':[{'role':'user' if x.remetente == 'cliente' else 'assistant', 'content':x.conteudo} for x in historico],
                'dados':{}, 'informacoes_pendentes':[]}
    resultado = chat_service.turno(contexto, settings.chat_max_mensagens_cliente - n)
    if resultado['origem'] == 'sistema':
        return {'tipo':'encaminhar', 'mensagem':resultado['mensagem']}
    if resultado['acao'] == 'continuar':
        return {'tipo':'pergunta', 'mensagem':resultado['mensagem']}
    tipo, rel = relatorio_service.montar_relatorio(contexto)
    medidas = rel['medidas_informadas']
    texto_medidas = ' x '.join(str(medidas[k]) for k in ('largura_cm','comprimento_cm','altura_cm') if medidas[k] is not None)
    relatorio = {'resumo':rel['resumo'] or 'Não informado', 'necessidade':rel['resumo'] or 'Não informado',
        'tipo_solicitacao':tipo, 'medidas_informadas':texto_medidas + ' cm' if texto_medidas else 'Não informado',
        'local_instalacao':rel['local_instalacao'] or 'Não informado', 'circulacao':'Não informado',
        'produtos_interesse':rel['produtos_relacionados'], 'sob_medida':bool(rel['sob_medida']),
        'informacoes_pendentes':rel['informacoes_pendentes'], 'encaminhar_funcionario':True}
    return {'tipo':'relatorio', 'mensagem':resultado['mensagem'].rstrip()[:950]+' Para finalizar, informe seu nome e telefone.', 'relatorio':relatorio}
