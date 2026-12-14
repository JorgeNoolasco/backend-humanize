# Conecta as rotas de solicitações às operações do repositório.

from src.repositories import solicitacoes_repository as repo
from src.utils.app_error import AppError

# Converte o modelo validado e delega a gravação da solicitação.
def criar(payload): return repo.criar(payload.model_dump())
# Delega a busca das solicitações ao repositório.
def listar(): return repo.listar()
# Busca uma solicitação e sinaliza erro se ela não existir.
def obter(solicitacao_id):
    item = repo.obter(solicitacao_id)
    if not item: raise AppError("Solicitação não encontrada.", 404, "NAO_ENCONTRADA")
    return item
