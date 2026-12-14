# Expõe a criação pública e o atendimento autenticado das solicitações.

from fastapi import APIRouter, Depends, Query, Request
from src.validators.solicitacao_validator import SolicitacaoInput, SolicitacaoPatch, Status, Tipo
from src.controllers import solicitacoes_controller as repo
from src.middlewares.autenticar import usuario_atual
from src.middlewares.limite_chat import limitar_solicitacao

router = APIRouter()


# Valida os dados, aplica o limite por IP e cria a solicitação.
@router.post("", status_code=201)
def post_solicitacao(payload: SolicitacaoInput, request: Request):
    limitar_solicitacao(request)
    return repo.criar(payload.model_dump())


# Lista os pedidos para usuário autenticado com filtros e paginação.
@router.get("")
def get_solicitacoes(status: Status | None = None, sob_medida: bool | None = None, tipo_solicitacao: Tipo | None = None,
                     limite: int = Query(default=50, ge=1, le=200), deslocamento: int = Query(default=0, ge=0), usuario=Depends(usuario_atual)):
    return repo.listar(status,sob_medida,tipo_solicitacao,limite,deslocamento)


# Mostra o detalhe completo de uma solicitação ao usuário autenticado.
@router.get("/{solicitacao_id}")
def get_solicitacao(solicitacao_id: int, usuario=Depends(usuario_atual)):
    return repo.obter(solicitacao_id)


# Solicita atualização de status e/ou sob medida, sujeita à regra de responsável.
@router.patch("/{solicitacao_id}")
def patch_solicitacao(solicitacao_id: int, payload: SolicitacaoPatch, usuario=Depends(usuario_atual)):
    return repo.atualizar(solicitacao_id,payload.model_dump(),usuario)


# Aceita apenas status e usa a mesma regra de permissão da atualização principal.
@router.patch("/{solicitacao_id}/status")
def patch_status(solicitacao_id: int, payload: SolicitacaoPatch, usuario=Depends(usuario_atual)):
    if payload.status is None or payload.sob_medida is not None:
        from src.utils.app_error import AppError
        raise AppError('Informe apenas o status.', 400, 'VALIDACAO')
    return repo.atualizar(solicitacao_id, payload.model_dump(), usuario)


# Retorna apenas o relatório pertencente à solicitação.
@router.get("/{solicitacao_id}/relatorio")
def relatorio(solicitacao_id: int, usuario=Depends(usuario_atual)): return repo.obter(solicitacao_id)["relatorio"]


# Retorna apenas o link de WhatsApp calculado para o cliente.
@router.get("/{solicitacao_id}/whatsapp")
def whatsapp(solicitacao_id: int, usuario=Depends(usuario_atual)): return {"link_whatsapp": repo.obter(solicitacao_id)["link_whatsapp"]}
