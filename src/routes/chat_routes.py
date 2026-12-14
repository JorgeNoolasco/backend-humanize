# Expõe a triagem por IA e mantém um caminho alternativo para compatibilidade.

from fastapi import APIRouter, Depends, Header, Request
from src.validators.chat_validator import ChatInput, MensagemSessao, FinalizarSessao
from src.middlewares.limite_chat import limite_chat, _limitar, limitar_solicitacao
from fastapi.responses import JSONResponse
from src.config.env import settings
from src.controllers import chat_controller

router = APIRouter()


# Abre sessão e retorna o token apenas na criação.
@router.post('/sessoes', status_code=201)
def criar_sessao(request: Request):
    return chat_controller.criar_sessao(request.client.host if request.client else 'desconhecido')


# Retorna o estado para quem apresentar o token correto.
@router.get('/sessoes/{sessao_id}/status')
def status_sessao(sessao_id: str, token: str | None = Header(default=None, alias='X-Sessao-Token')):
    return chat_controller.status_sessao(sessao_id, token)


# Valida e encaminha uma mensagem da sessão.
@router.post('/sessoes/{sessao_id}/mensagens')
def mensagem_sessao(sessao_id: str, payload: MensagemSessao, request: Request,
                    token: str | None = Header(default=None, alias='X-Sessao-Token')):
    _limitar(request, 'mensagens_sessao', settings.chat_mensagens_por_ip_hora, 3600)
    return chat_controller.mensagem_sessao(sessao_id, token, payload.conteudo)


# Finaliza o pedido ou descarta a conversa.
@router.post('/sessoes/{sessao_id}/finalizar', status_code=201)
def finalizar_sessao(sessao_id: str, payload: FinalizarSessao, request: Request,
                     token: str | None = Header(default=None, alias='X-Sessao-Token')):
    if not payload.descartar:
        limitar_solicitacao(request)
    status, resultado = chat_controller.finalizar_sessao(sessao_id, token, payload)
    return JSONResponse(status_code=status, content=resultado)


# Recebe o histórico completo e passa a conversa para a triagem.
@router.post("", dependencies=[Depends(limite_chat)])
def post_mensagem(payload: ChatInput): return chat_controller.conversar(payload)


# Expõe o mesmo fluxo no caminho antigo, oculto no Swagger.
@router.post("/mensagens", dependencies=[Depends(limite_chat)], include_in_schema=False)
def post_mensagem_legada(payload: ChatInput): return chat_controller.conversar(payload)
