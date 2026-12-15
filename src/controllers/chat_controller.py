"""Encaminha as operações das sessões ao serviço de chat."""

from src.services import chat_service as service


def criar():
    """Solicita ao serviço a criação de uma sessão de chat."""

    return service.criar()


def consentir(sid, token, payload):
    """Encaminha a decisão de consentimento para o serviço.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    return service.consentir(sid, token, payload)


def contato(sid, token, payload, editar=False):
    """Encaminha os dados de contato para inclusão ou correção.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
        editar: Indica se o contato existente deve ser corrigido.
    """

    return service.contato(sid, token, payload, editar)


def mensagem(sid, token, payload, chave=None):
    """Encaminha uma mensagem e sua chave opcional de idempotência.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
        chave: Chave que identifica a operação ou a janela de limite.
    """

    return service.mensagem(sid, token, payload, chave)


def encaminhar(sid, token):
    """Solicita a transferência da sessão para atendimento humano.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
    """

    return service.encaminhar(sid, token)
