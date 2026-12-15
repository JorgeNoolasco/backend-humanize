"""Autentica usuários internos e emite tokens de acesso."""

# Consulta o usuário, confere a senha e emite um token de acesso.

from src.repositories.usuarios_repository import buscar_por_email
from src.utils.security import verificar_senha, criar_token
from src.utils.app_error import AppError


# Busca o usuário ativo pelo e-mail, verifica a senha e assina o token contendo ID e perfil.
def autenticar(payload):
    # A consulta já filtra usuários inativos; uma senha incorreta produz o mesmo erro.
    """Confere as credenciais de um usuário ativo e emite um JWT.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    usuario = buscar_por_email(payload.email)
    if not usuario or not verificar_senha(payload.senha, usuario["senha_hash"]):
        raise AppError("E-mail ou senha inválidos.", 401, "CREDENCIAIS_INVALIDAS")
    # O token guarda o ID em sub e também copia o perfil existente neste momento.
    token = criar_token({"sub": str(usuario["id"]), "perfil": usuario["perfil"]})
    return {"access_token": token, "token_type": "bearer"}
