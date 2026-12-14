"""Acesso às operações de catálogo usadas pelos controladores."""
from src.repositories import catalogo_repository as repo


# Busca aplicações ativas.
def listar_aplicacoes(): return repo.listar_aplicacoes()
# Busca categorias ativas.
def listar_categorias(): return repo.listar_categorias()
# Repassa filtros ao repositório.
def listar_produtos(*args, **kwargs): return repo.listar_produtos(*args, **kwargs)
# Busca produtos pelos IDs informados.
def buscar_por_ids(ids): return repo.buscar_por_ids(ids)
