from fastapi import APIRouter, Depends, Query, Request
from src.validators.solicitacao_validator import SolicitacaoInput, SolicitacaoPatch, Status, Tipo
from src.repositories import solicitacoes_repository as repo
from src.middlewares.autenticar import usuario_atual
from src.middlewares.limite_chat import limitar_solicitacao

router = APIRouter()


@router.post("", status_code=201)
def post_solicitacao(payload: SolicitacaoInput, request: Request):
    limitar_solicitacao(request)
    return repo.criar(payload.model_dump())


@router.get("")
def get_solicitacoes(status: Status | None = None, sob_medida: bool | None = None, tipo_solicitacao: Tipo | None = None,
                     limite: int = Query(default=50, ge=1, le=200), deslocamento: int = Query(default=0, ge=0), usuario=Depends(usuario_atual)):
    return repo.listar(status,sob_medida,tipo_solicitacao,limite,deslocamento)


@router.get("/{solicitacao_id}")
def get_solicitacao(solicitacao_id: int, usuario=Depends(usuario_atual)):
    return repo.obter(solicitacao_id)


@router.patch("/{solicitacao_id}")
def patch_solicitacao(solicitacao_id: int, payload: SolicitacaoPatch, usuario=Depends(usuario_atual)):
    return repo.atualizar(solicitacao_id,payload.model_dump(),usuario)


@router.patch("/{solicitacao_id}/status")
def patch_status(solicitacao_id: int, payload: SolicitacaoPatch, usuario=Depends(usuario_atual)):
    if payload.status is None or payload.sob_medida is not None:
        from src.utils.app_error import AppError
        raise AppError('Informe apenas o status.', 400, 'VALIDACAO')
    return repo.atualizar(solicitacao_id, payload.model_dump(), usuario)


@router.get("/{solicitacao_id}/relatorio")
def relatorio(solicitacao_id: int, usuario=Depends(usuario_atual)): return repo.obter(solicitacao_id)["relatorio"]


@router.get("/{solicitacao_id}/whatsapp")
def whatsapp(solicitacao_id: int, usuario=Depends(usuario_atual)): return {"link_whatsapp": repo.obter(solicitacao_id)["link_whatsapp"]}
