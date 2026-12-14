# Conecta as rotas do catálogo às consultas e valida IDs repetidos.

from src.repositories import catalogo_repository as repo
from src.utils.app_error import AppError

# Delega ao repositório a busca das aplicações ativas.
def aplicacoes(): return repo.listar_aplicacoes()
# Delega ao repositório a busca das categorias ativas.
def categorias(): return repo.listar_categorias()
# Repassa os filtros recebidos à consulta de produtos.
def produtos(categoria_id=None, aplicacao_id=None, busca=None):
    return repo.listar_produtos(categoria_id, aplicacao_id, busca)
# Rejeita identificadores repetidos e busca os produtos ativos pelos IDs recebidos.
def comparar(ids):
    if len(set(ids)) != len(ids): raise AppError("IDs duplicados.", 422, "IDS_DUPLICADOS")
    return repo.buscar_por_ids(ids)
