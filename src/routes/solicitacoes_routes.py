from fastapi import APIRouter, Depends
from src.validators.solicitacao_validator import SolicitacaoInput
from src.controllers.solicitacoes_controller import criar, listar, obter
from src.middlewares.autenticar import usuario_atual

router = APIRouter()

@router.post("")
def post_solicitacao(payload: SolicitacaoInput): return criar(payload)

@router.get("")
def get_solicitacoes(usuario=Depends(usuario_atual)): return listar()

@router.get("/{solicitacao_id}")
def get_solicitacao(solicitacao_id: int, usuario=Depends(usuario_atual)):
    return obter(solicitacao_id)
