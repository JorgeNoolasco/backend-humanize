from src.repositories.usuarios_repository import buscar_por_email
from src.utils.security import verificar_senha, criar_token
from src.utils.app_error import AppError

def autenticar(payload):
    usuario = buscar_por_email(payload.email)
    if not usuario or not verificar_senha(payload.senha, usuario["senha_hash"]):
        raise AppError("E-mail ou senha inválidos.", 401, "CREDENCIAIS_INVALIDAS")
    token = criar_token({"sub": str(usuario["id"]), "perfil": usuario["perfil"]})
    return {"access_token": token, "token_type": "bearer"}
