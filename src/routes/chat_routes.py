# Expõe o envio de mensagens ao assistente com limite por IP.

from fastapi import APIRouter, Depends, Request
from src.validators.chat_validator import ChatInput
from src.middlewares.limite_chat import limite_chat
from src.controllers.chat_controller import conversar

router = APIRouter()

# Aplica o limite por IP e encaminha mensagem e histórico ao controlador de chat.
# O FastAPI executa limite_chat antes de chamar a função que processa a mensagem.
@router.post("/mensagens", dependencies=[Depends(limite_chat)])
def post_mensagem(payload: ChatInput, request: Request):
    return conversar(payload)
