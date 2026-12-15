"""Abre conexões Psycopg e controla o ciclo de vida das transações."""

# O gerenciador de contexto garante que a conexão seja encerrada ao sair do bloco.
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from src.config.env import settings


@contextmanager
def get_db(direct=False):
    """Disponibiliza uma conexão PostgreSQL e encerra sua transação ao sair.

    Args:
        direct: Seleciona a URL direta quando disponível, usada em operações administrativas.

    Yields:
        Conexão cujas consultas retornam linhas no formato de dicionário.

    Raises:
        RuntimeError: Se a URL do banco não estiver configurada.
    """

    # A conexão direta é preferida para migrations; as consultas usam a URL principal.
    url = (
        (settings.database_url_unpooled or settings.database_url)
        if direct
        else settings.database_url
    )
    if not url:
        raise RuntimeError("DATABASE_URL não configurada")
    # A conexão é encerrada a cada operação; pooling de rede é responsabilidade do provedor.
    # O contexto do Psycopg confirma a transação em sucesso e reverte em exceção.
    with psycopg.connect(
        url,
        row_factory=dict_row,
        connect_timeout=settings.database_connect_timeout,
        prepare_threshold=None,
    ) as conn:
        # SET LOCAL permanece apenas na transação, compatível com o pooler em modo transaction.
        conn.execute(
            "SELECT set_config('statement_timeout', %s, true)",
            (str(settings.database_statement_timeout_ms),),
        )
        yield conn
