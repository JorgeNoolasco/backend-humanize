from src.repositories import catalogo_repository as repo
from src.utils.app_error import AppError

def aplicacoes(): return repo.listar_aplicacoes()
def categorias(): return repo.listar_categorias()
def produtos(categoria_id=None, aplicacao_id=None, busca=None):
    return repo.listar_produtos(categoria_id, aplicacao_id, busca)
def comparar(ids):
    if len(set(ids)) != len(ids): raise AppError("IDs duplicados.", 422, "IDS_DUPLICADOS")
    return repo.buscar_por_ids(ids)
