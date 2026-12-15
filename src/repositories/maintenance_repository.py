"""Executa consultas de prontidão e limpeza de dados expirados."""

from src.config.db import get_db


def readiness():
    """Executa uma consulta simples para verificar o acesso ao banco."""

    with get_db() as conn:
        conn.execute("SELECT 1").fetchone()


def limpar_sessoes():
    """Remove sessões expiradas e contadores antigos de limite."""

    with get_db() as conn:
        conn.execute("DELETE FROM sessoes_chat WHERE expira_em <= now()")
        conn.execute(
            "DELETE FROM rate_limits WHERE janela < now() - interval '2 hours'"
        )
