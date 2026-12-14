# Expõe login, dados do usuário autenticado e logout sem estado.

from fastapi import APIRouter, Depends, Request, Response
from src.validators.auth_validator import LoginInput
from src.controllers.auth_controller import autenticar
from src.middlewares.autenticar import usuario_atual

router = APIRouter()


# Encaminha credenciais e IP para a rotina de autenticação.
@router.post("/login")
def post_login(payload: LoginInput, request: Request):
    return autenticar(payload, request.client.host if request.client else "desconhecido")


# Devolve os dados públicos básicos da identidade autenticada.
@router.get("/me")
def me(usuario=Depends(usuario_atual)):
    return {k: usuario[k] for k in ("id", "nome", "perfil")}


# Responde ao logout; como o JWT é sem estado, este endpoint não o revoga.
@router.post("/logout", status_code=204)
def logout(usuario=Depends(usuario_atual)):
    return Response(status_code=204)
