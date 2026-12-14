# Expõe a criação pública e a consulta autenticada de solicitações.

from fastapi import APIRouter, Depends
from src.validators.solicitacao_validator import SolicitacaoInput
from src.controllers.solicitacoes_controller import criar, listar, obter
from src.middlewares.autenticar import usuario_atual

router = APIRouter()

# Recebe os dados validados e solicita a criação de um atendimento.
# Criar é público; as duas consultas abaixo exigem a dependência usuario_atual.
@router.post("")
def post_solicitacao(payload: SolicitacaoInput): return criar(payload)

# Exige token de acesso e retorna a lista de solicitações.
@router.get("")
def get_solicitacoes(usuario=Depends(usuario_atual)): return listar()

# Exige token de acesso e busca a solicitação pelo identificador.
@router.get("/{solicitacao_id}")
def get_solicitacao(solicitacao_id: int, usuario=Depends(usuario_atual)):
    return obter(solicitacao_id)
