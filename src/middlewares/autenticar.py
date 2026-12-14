# Extrai e decodifica o token Bearer fornecido na requisição.

from fastapi import Header
from src.utils.security import decodificar_token
from src.utils.app_error import AppError

# Exige o prefixo Bearer e decodifica o token; este fluxo não consulta o banco novamente.
def usuario_atual(authorization: str | None = Header(default=None)):
    # O formato esperado do cabeçalho é "Authorization: Bearer <token>".
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("Token não informado.", 401, "TOKEN_AUSENTE")
    # Apenas o conteúdo validado do token é devolvido; não há consulta ao usuário aqui.
    return decodificar_token(authorization.split(" ", 1)[1])
