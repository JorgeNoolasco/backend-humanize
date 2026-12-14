"""Encaminha as consultas do catálogo ao serviço."""
from src.services import catalogo_service as service


def listar_aplicacoes(): return service.listar_aplicacoes()
def listar_categorias(): return service.listar_categorias()
def listar_produtos(*args, **kwargs): return service.listar_produtos(*args, **kwargs)
def buscar_por_ids(ids): return service.buscar_por_ids(ids)
