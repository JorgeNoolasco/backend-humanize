from fastapi import APIRouter, Depends
from src.validators.chat_validator import ChatInput
from src.middlewares.limite_chat import limite_chat
from src.controllers.chat_controller import conversar

router = APIRouter()


@router.post("", dependencies=[Depends(limite_chat)])
def post_mensagem(payload: ChatInput): return conversar(payload)


@router.post("/mensagens", dependencies=[Depends(limite_chat)], include_in_schema=False)
def post_mensagem_legada(payload: ChatInput): return conversar(payload)
