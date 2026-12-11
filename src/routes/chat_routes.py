from fastapi import APIRouter, Depends, Request
from src.validators.chat_validator import ChatInput
from src.middlewares.limite_chat import limite_chat
from src.controllers.chat_controller import conversar

router = APIRouter()

@router.post("/mensagens", dependencies=[Depends(limite_chat)])
def post_mensagem(payload: ChatInput, request: Request):
    return conversar(payload)
