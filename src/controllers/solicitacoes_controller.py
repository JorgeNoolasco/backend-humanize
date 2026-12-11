from src.repositories import solicitacoes_repository as repo
from src.utils.app_error import AppError

def criar(payload): return repo.criar(payload.model_dump())
def listar(): return repo.listar()
def obter(solicitacao_id):
    item = repo.obter(solicitacao_id)
    if not item: raise AppError("Solicitação não encontrada.", 404, "NAO_ENCONTRADA")
    return item
