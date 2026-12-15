"""Aplica limites persistentes e identifica a origem da requisição."""

import hashlib
import ipaddress
from src.config.env import settings
from src.config.db import get_db
from src.utils.app_error import AppError


def limitar(chave, limite):
    # A contagem é atômica entre instâncias.
    """Incrementa o contador persistente e rejeita o excesso de requisições.

    Args:
        chave: Chave que identifica a operação ou a janela de limite.
        limite: Quantidade máxima permitida na janela configurada.
    """

    # O hash evita guardar a chave original diretamente na tabela de limites.
    chave = hashlib.sha256(chave.encode()).hexdigest()
    # O incremento ocorre no PostgreSQL para ser compartilhado entre instâncias.
    with get_db() as conn:
        row = conn.execute(
            """INSERT INTO rate_limits(chave,janela,total) VALUES(%s,date_trunc('hour',now()),1)
          ON CONFLICT(chave,janela) DO UPDATE SET total=rate_limits.total+1 RETURNING total""",
            (chave,),
        ).fetchone()
    # O excesso é informado somente após o contador persistente ser atualizado.
    if row["total"] > limite:
        raise AppError("Limite de requisições atingido.", 429, "LIMITE_ATINGIDO")


def ip_request(request):
    # Só habilitar quando todo o tráfego chega diretamente pela Vercel, sem proxy externo confiável.
    """Obtém o IP observado ou o cabeçalho Vercel quando explicitamente confiável.

    Args:
        request: Requisição HTTP recebida pela aplicação.

    Returns:
        Endereço IP utilizado como parte da chave de limitação.
    """

    if settings.vercel == "1" and settings.trust_vercel_forwarded_ip:
        try:
            return str(
                ipaddress.ip_address(request.headers.get("x-forwarded-for", "").strip())
            )
        except ValueError:
            pass
    return request.client.host if request.client else "desconhecido"
