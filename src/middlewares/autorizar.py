"""Restringe operações administrativas ao perfil autorizado."""

# Reúne a dependência que restringe operações ao perfil administrador.

from fastapi import Depends

from src.middlewares.autenticar import usuario_atual
from src.utils.app_error import AppError


# Bloqueia usuários autenticados cujo perfil atual não seja admin.
def exigir_admin(usuario=Depends(usuario_atual)):
    """Exige que o usuário autenticado tenha o perfil administrador.

    Args:
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Os dados do usuário administrador autenticado.
    """

    # O perfil usado aqui vem da consulta ao usuário ativo, não apenas do JWT.
    if usuario.get("perfil") != "admin":
        raise AppError(
            "Acesso permitido somente ao administrador.", 403, "ACESSO_NEGADO"
        )
    return usuario
