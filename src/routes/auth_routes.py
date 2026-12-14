# Expõe login, dados do usuário autenticado e logout sem estado.

from fastapi import APIRouter
from src.validators.auth_validator import LoginInput
from src.controllers.auth_controller import autenticar

router = APIRouter()

# Valida as credenciais recebidas e as encaminha ao controlador de autenticação.
@router.post("/login")
def post_login(payload: LoginInput): return autenticar(payload)
