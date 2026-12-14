from fastapi import APIRouter, Depends, Header, Request
from src.validators.chat_validator import ChatInput
from src.middlewares.limite_chat import limite_chat
from src.controllers.chat_controller import conversar
from src.services import sessao_service

router = APIRouter()


@router.post('/sessoes', status_code=201)
def criar_sessao(request: Request):
    return sessao_service.criar(request.client.host if request.client else 'desconhecido')


@router.get('/sessoes/{sessao_id}/status')
def status_sessao(sessao_id: str, token: str | None = Header(default=None, alias='X-Sessao-Token')):
    return sessao_service.status(sessao_id, token)


@router.post("", dependencies=[Depends(limite_chat)])
def post_mensagem(payload: ChatInput): return conversar(payload)


@router.post("/mensagens", dependencies=[Depends(limite_chat)], include_in_schema=False)
def post_mensagem_legada(payload: ChatInput): return conversar(payload)
