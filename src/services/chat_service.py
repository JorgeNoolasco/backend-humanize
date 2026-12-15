"""Orquestra o atendimento e a transição das sessões de chat."""

import secrets
from pydantic import ValidationError
from src.config.env import settings
from src.repositories import chat_repository as repo
from src.services.privacy_service import filtrar
from src.services.ia_service import consultar_ia
from src.services.prompt_service import montar_prompt
from src.services.triagem_service import validar_triagem
from src.utils.app_error import AppError


def estado(etapa, count=0, **kwargs):
    """Monta a resposta pública de etapa e quantidade restante de mensagens.

    Args:
        etapa: Etapa atual do atendimento.
        count: Quantidade de mensagens já processadas.
        kwargs: Campos adicionais a incluir na resposta de estado.
    """

    return {
        "etapa": etapa,
        "conversa_finalizada": etapa in ("analise", "contato", "enviado"),
        "mensagens_restantes": (
            0
            if etapa in ("analise", "contato", "enviado", "expirado")
            else max(0, settings.chat_max_messages - count)
        ),
        **kwargs,
    }


def criar():
    """Abre uma sessão e apresenta o aviso inicial de privacidade."""

    sid, token = repo.criar()
    return estado(
        "aviso_privacidade",
        sessao_id=sid,
        sessao_token=token,
        mensagem="Olá! Seus dados serão usados para atendimento comercial. Você concorda?",
    )


def consentir(sid, token, payload):
    """Encaminha o consentimento e seleciona a mensagem da próxima etapa.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    etapa = repo.consentir(sid, token, payload.consentimento)
    msg = {
        "expirado": "Sem consentimento não podemos registrar seus dados. Procure outro canal de atendimento.",
        "coleta_dados": "Informe nome, telefone e e-mail opcional.",
        "conversa": "Conte como podemos ajudar com sua obra.",
    }[etapa]
    return estado(etapa, mensagem=msg)


def contato(sid, token, payload, editar=False):
    """Valida o contato antes de registrá-lo ou corrigi-lo.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
        editar: Indica se o contato existente deve ser corrigido.
    """

    try:
        dados = payload.validar_contato()
    except ValidationError as exc:
        raise AppError("Contato inválido.", 422, "CONTATO_INVALIDO") from exc
    etapa, count = repo.salvar_contato(sid, token, dados, editar)
    return estado(
        etapa,
        count,
        mensagem=(
            "Conte como podemos ajudar com sua obra."
            if etapa == "conversa"
            else "Contato registrado."
        ),
    )


def encaminhar(sid, token):
    """Encaminha a sessão para atendimento humano.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
    """

    return estado(
        "contato",
        repo.encaminhar(sid, token),
        mensagem="Continue para atendimento humano.",
    )


def mensagem(sid, token, payload, chave=None):
    """Reserva, filtra e processa uma mensagem sem manter a transação durante a IA.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
        chave: Chave que identifica a operação ou a janela de limite.
    """

    if chave is not None and (
        len(chave) < 16 or len(chave) > 128 or not chave.isascii()
    ):
        raise AppError("Chave de idempotência inválida.", 422, "IDEMPOTENCIA_INVALIDA")
    # Sem chave enviada, gera uma chave própria, mas reenvios não serão deduplicados.
    chave = chave or secrets.token_urlsafe(32)
    # A reserva é persistida em uma transação curta antes da chamada externa.
    s, operacao, chave_hash, anterior = repo.reservar(
        sid, token, chave, payload.mensagem
    )
    # Um reenvio concluído devolve o resultado anterior sem repetir a chamada à IA.
    if anterior is not None:
        return anterior
    try:
        # Mensagem e histórico são filtrados antes de montar o contexto da IA.
        texto = filtrar(payload.mensagem, s["dados_contato"])
        historico = [
            {
                "role": item["role"],
                "content": filtrar(item["content"], s["dados_contato"]),
            }
            for item in s["contexto"]
            if item.get("role") in ("user", "assistant")
        ]
        # A chamada ao provedor ocorre depois que a conexão da reserva foi encerrada.
        resultado = consultar_ia(montar_prompt(texto, historico, s["dados_contato"]))

        # A resposta é revalidada em nova transação antes de alterar a sessão.
        def preparar(conn, sessao):
            """Valida a resposta e prepara a nova triagem e o contexto da sessão.

            Args:
                conn: Conexão PostgreSQL da transação corrente.
                sessao: Dados persistidos da sessão em processamento.
            """

            triagem, _ = validar_triagem(
                conn, resultado["triagem"], sessao["dados_contato"]
            )
            resposta = filtrar(resultado["resposta"], sessao["dados_contato"])
            count = sessao["mensagens_count"] + 1
            # A finalização antecipada só ocorre com a opção habilitada e dados mínimos.
            completa = bool(
                triagem["encaminhar_funcionario"]
                and triagem["resumo"]
                and triagem["necessidade"]
                and not triagem["informacoes_pendentes"]
            )
            etapa = (
                "analise"
                if count >= settings.chat_max_messages
                or (settings.chat_early_handoff_enabled and completa)
                else "conversa"
            )
            final = estado(etapa, count, resposta=resposta, triagem=triagem)
            contexto = sessao["contexto"] + [
                {"role": "user", "content": texto},
                {"role": "assistant", "content": resposta},
            ]
            return final, contexto, triagem, count

        return repo.finalizar(sid, token, operacao, chave_hash, preparar)
    # Em falha, tenta liberar apenas a reserva pertencente a esta operação.
    except Exception:
        try:
            repo.liberar(sid, operacao, chave_hash)
        # Uma falha na liberação não deve ocultar a exceção original.
        except Exception:
            pass
        raise
