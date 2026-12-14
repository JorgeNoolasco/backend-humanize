from fastapi import Header
from src.utils.security import decodificar_token
from src.utils.app_error import AppError
from src.repositories.usuarios_repository import buscar_por_id


def usuario_atual_opcional(authorization: str | None = Header(default=None)):
    if not authorization:
        return None
    if not authorization.startswith("Bearer "):
        raise AppError("Token inválido.", 401, "NAO_AUTENTICADO")
    dados = decodificar_token(authorization[7:])
    try:
        usuario = buscar_por_id(int(dados["sub"]))
    except (KeyError, ValueError, TypeError):
        raise AppError("Token inválido.", 401, "NAO_AUTENTICADO")
    if not usuario or not usuario["ativo"]:
        raise AppError("Usuário não autenticado.", 401, "NAO_AUTENTICADO")
    return usuario


def usuario_atual(authorization: str | None = Header(default=None)):
    usuario = usuario_atual_opcional(authorization)
    if not usuario:
        raise AppError("Autenticação necessária.", 401, "NAO_AUTENTICADO")
    return usuario
