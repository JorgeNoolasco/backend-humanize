"""Encaminha as consultas do catálogo ao serviço."""
from src.services import catalogo_service as service


# Solicita as aplicações ativas.
def listar_aplicacoes(): return service.listar_aplicacoes()
# Solicita as categorias ativas.
def listar_categorias(): return service.listar_categorias()
# Repassa filtros para consulta dos produtos.
def listar_produtos(*args, **kwargs): return service.listar_produtos(*args, **kwargs)
# Solicita produtos para comparação.
def buscar_por_ids(ids): return service.buscar_por_ids(ids)
