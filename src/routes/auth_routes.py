from fastapi import APIRouter, Depends, Request, Response
from src.validators.auth_validator import LoginInput
from src.controllers.auth_controller import autenticar
from src.middlewares.autenticar import usuario_atual

router = APIRouter()


@router.post("/login")
def post_login(payload: LoginInput, request: Request):
    return autenticar(payload, request.client.host if request.client else "desconhecido")


@router.get("/me")
def me(usuario=Depends(usuario_atual)):
    return {k: usuario[k] for k in ("id", "nome", "perfil")}


@router.post("/logout", status_code=204)
def logout(usuario=Depends(usuario_atual)):
    return Response(status_code=204)
