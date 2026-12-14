# Reúne a dependência que restringe operações ao perfil administrador.

from fastapi import Depends
from src.middlewares.autenticar import usuario_atual
from src.utils.app_error import AppError

# Bloqueia usuários autenticados cujo perfil atual não seja admin.
def exigir_admin(usuario=Depends(usuario_atual)):
    if usuario.get("perfil") != "admin":
        raise AppError("Acesso permitido somente ao administrador.", 403, "SEM_PERMISSAO")
    return usuario
