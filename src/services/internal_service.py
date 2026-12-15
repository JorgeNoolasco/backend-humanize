"""Protege e encaminha rotinas internas de manutenção."""

import hmac
from src.repositories import maintenance_repository as repo
from src.config.env import settings
from src.utils.app_error import AppError


def readiness():
    """Consulta a prontidão do banco e retorna o estado da API."""

    repo.readiness()
    return {"status": "ok"}


def limpar_sessoes(authorization):
    """Confere o segredo interno antes de limpar dados expirados.

    Args:
        authorization: Valor do cabeçalho de autorização recebido.
    """

    if not settings.cron_secret or not hmac.compare_digest(
        authorization, "Bearer " + settings.cron_secret
    ):
        raise AppError("Não encontrado.", 404, "NAO_ENCONTRADO")
    repo.limpar_sessoes()
    return {"status": "ok"}
