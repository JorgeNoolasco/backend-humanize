"""Aplica limites persistentes e identifica a origem da requisicao."""

import hashlib
import ipaddress
import logging

from src.config.db import get_db
from src.config.env import settings
from src.utils.app_error import AppError

logger = logging.getLogger(__name__)


def limitar(chave, limite, conn=None, escopo="requisicao"):
    """Incrementa atomicamente o contador por hora e rejeita o excesso.

    `conn` permite incluir a contagem na mesma transacao de uma solicitacao.
    A chave original nunca e persistida nem incluida nos logs.
    """
    chave_hash = hashlib.sha256(chave.encode()).hexdigest()

    def incrementar(conexao):
        return conexao.execute(
            """INSERT INTO rate_limits(chave,janela,total)
            VALUES(%s,date_trunc('hour',now()),1)
            ON CONFLICT(chave,janela) DO UPDATE
              SET total=rate_limits.total+1
            RETURNING total,GREATEST(1,CEIL(EXTRACT(EPOCH FROM
              (janela + interval '1 hour' - now())))::integer) AS retry_after""",
            (chave_hash,),
        ).fetchone()

    if conn is None:
        with get_db() as conexao:
            row = incrementar(conexao)
    else:
        row = incrementar(conn)

    if row["total"] > limite:
        retry_after = int(row["retry_after"])
        categoria = escopo if escopo in {"login", "chat", "chat-criar", "solicitacao"} else "requisicao"
        logger.warning(
            "rate_limit_blocked escopo=%s total=%d limite=%d retry_after=%d",
            categoria, row["total"], limite, retry_after,
        )
        raise AppError(
            "Limite de requisicoes atingido.", 429, "LIMITE_ATINGIDO",
            headers={"Retry-After": str(retry_after)},
        )


def ip_request(request):
    """Usa IP observado pela Vercel somente com confianca habilitada.

    O X-Forwarded-For de Vercel e um IP unico quando o trafego chega
    diretamente a ela. Cadeias ou valores invalidos nunca sao interpretados
    como uma lista confiavel: nesse caso usamos o peer observado pelo ASGI.
    """
    if settings.vercel == "1" and settings.trust_vercel_forwarded_ip:
        try:
            forwarded = request.headers.get("x-vercel-forwarded-for")
            if forwarded is None:
                forwarded = request.headers.get("x-forwarded-for", "")
            if forwarded and "," not in forwarded:
                return str(ipaddress.ip_address(forwarded.strip()))
        except ValueError:
            pass

    observed = request.client.host if request.client else None
    try:
        return str(ipaddress.ip_address(observed)) if observed else "desconhecido"
    except ValueError:
        return "desconhecido"
