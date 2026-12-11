from fastapi import Header
from src.utils.security import decodificar_token
from src.utils.app_error import AppError

def usuario_atual(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("Token não informado.", 401, "TOKEN_AUSENTE")
    return decodificar_token(authorization.split(" ", 1)[1])
