"""Abre conexões Psycopg e controla o ciclo de vida das transações."""

import logging

# O gerenciador de contexto garante que a conexão seja encerrada ao sair do bloco.
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from src.config.env import settings


def _motivo_conexao(erro):
    """Classifica a falha sem registrar a string de conexão ou a mensagem bruta."""

    if isinstance(erro, psycopg.errors.ConnectionTimeout):
        return "tempo limite"
    mensagem = str(erro).lower()
    for trechos, motivo in (
        (("root certificate file", "sslrootcert"), "arquivo de CA TLS"),
        (
            ("root certificate", "certificate verify failed", "server certificate"),
            "certificado TLS",
        ),
        (
            (
                "password authentication failed",
                "authentication failed",
                "no password supplied",
            ),
            "autenticação PostgreSQL",
        ),
        (("could not translate host", "name or service not known"), "resolução DNS"),
        (("connection refused",), "conexão recusada"),
        (("timeout expired", "timed out"), "tempo limite"),
        (("does not exist",), "recurso PostgreSQL ausente"),
    ):
        if any(trecho in mensagem for trecho in trechos):
            return motivo
    return type(erro).__name__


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
    url_direta = settings.database_url_unpooled if direct else ""
    url = url_direta or settings.database_url
    if not url:
        raise RuntimeError("DATABASE_URL não configurada")
    # A conexão é encerrada a cada operação; pooling de rede é responsabilidade do provedor.
    # O contexto do Psycopg confirma a transação em sucesso e reverte em exceção.
    try:
        conexao = psycopg.connect(
            url,
            row_factory=dict_row,
            connect_timeout=settings.database_connect_timeout,
            prepare_threshold=None,
        )
    except psycopg.OperationalError as exc:
        origem = "DATABASE_URL_UNPOOLED" if url_direta else "DATABASE_URL"
        logging.getLogger(__name__).warning(
            "Falha de conexão PostgreSQL (%s): %s", origem, _motivo_conexao(exc)
        )
        raise
    with conexao as conn:
        # SET LOCAL permanece apenas na transação, compatível com o pooler em modo transaction.
        conn.execute(
            "SELECT set_config('statement_timeout', %s, true)",
            (str(settings.database_statement_timeout_ms),),
        )
        yield conn
