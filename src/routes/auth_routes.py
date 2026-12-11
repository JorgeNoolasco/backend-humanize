from fastapi import APIRouter
from src.validators.auth_validator import LoginInput
from src.controllers.auth_controller import autenticar

router = APIRouter()

@router.post("/login")
def post_login(payload: LoginInput): return autenticar(payload)
