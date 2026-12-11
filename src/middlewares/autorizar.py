from fastapi import Depends
from src.middlewares.autenticar import usuario_atual
from src.utils.app_error import AppError

def exigir_admin(usuario=Depends(usuario_atual)):
    if usuario.get("perfil") != "admin":
        raise AppError("Acesso permitido somente ao administrador.", 403, "ACESSO_NEGADO")
    return usuario
