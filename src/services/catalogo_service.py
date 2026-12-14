"""Acesso às operações de catálogo usadas pelos controladores."""
from src.repositories import catalogo_repository as repo


def listar_aplicacoes(): return repo.listar_aplicacoes()
def listar_categorias(): return repo.listar_categorias()
def listar_produtos(*args, **kwargs): return repo.listar_produtos(*args, **kwargs)
def buscar_por_ids(ids): return repo.buscar_por_ids(ids)
