"""Autentica o token e consulta o estado atual do usuário."""

from fastapi import Header
from src.config.db import get_db
from src.utils.security import decodificar_token
from src.utils.app_error import AppError


def usuario_atual(authorization: str | None = Header(default=None)):
    """Valida o Bearer e consulta o usuário ativo no banco.

    Args:
        authorization: Valor do cabeçalho de autorização recebido.

    Returns:
        Identificador, nome, e-mail e perfil do usuário ativo.
    """

    # O prefixo Bearer separa o esquema de autenticação do token assinado.
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("Token não informado.", 401, "TOKEN_AUSENTE")
    # O JWT é validado antes de consultar o usuário no banco.
    token = decodificar_token(authorization[7:])
    try:
        uid = int(token["sub"])
    except (KeyError, ValueError, TypeError):
        raise AppError("Token inválido.", 401, "TOKEN_INVALIDO")
    # A consulta ao banco revoga o acesso de usuários desativados, mesmo com JWT válido.
    with get_db() as conn:
        user = conn.execute(
            "SELECT id,nome,email,perfil FROM usuarios WHERE id=%s AND ativo", (uid,)
        ).fetchone()
    if not user:
        raise AppError("Usuário inativo ou inexistente.", 401, "TOKEN_INVALIDO")
    return user
