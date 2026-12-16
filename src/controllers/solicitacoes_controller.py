"""Intermedeia consultas e alterações das solicitações."""

from src.repositories import solicitacoes_repository as repo
from src.utils.app_error import AppError


def criar(payload, chave, origem=None, limite=None):
    """Encaminha os dados validados e a chave de idempotência para gravação.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
        chave: Chave que identifica a operação ou a janela de limite.
    """

    return repo.criar(payload.model_dump(), chave, origem, limite)


def listar():
    """Lista os dados administrativos resumidos das solicitações."""

    return repo.listar()


def contagem():
    """Consulta as quantidades de solicitações por status."""

    return repo.contagem()


def obter(sid):
    """Busca uma solicitação ou informa que ela não existe.

    Args:
        sid: Identificador da sessão de chat.
    """

    item = repo.obter(sid)
    if not item:
        raise AppError("Solicitação não encontrada.", 404, "NAO_ENCONTRADA")
    return item


def atualizar(sid, payload):
    """Valida os campos informados e encaminha a alteração administrativa.

    Args:
        sid: Identificador da sessão de chat.
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    # Apenas campos explicitamente enviados entram na atualização administrativa.
    dados = payload.model_dump(exclude_unset=True)
    if dados.get("status", "x") is None:
        raise AppError("Valor inválido.", 422, "ALTERACAO_INVALIDA")
    return repo.atualizar(sid, dados)

if __name__ == "__main__":
    pass
    