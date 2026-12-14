# Expõe as consultas públicas do catálogo e a comparação de produtos.

from fastapi import APIRouter, Query
from src.controllers.catalogo_controller import aplicacoes, categorias, produtos, comparar

# As funções abaixo delegam a busca e a comparação ao controlador de catálogo.
router = APIRouter()

# Retorna as aplicações disponíveis no catálogo.
@router.get("/aplicacoes")
def get_aplicacoes(): return aplicacoes()

# Retorna as categorias ativas do catálogo.
@router.get("/categorias")
def get_categorias(): return categorias()

# Repassa ao controlador os filtros opcionais de categoria, aplicação e texto.
@router.get("/produtos")
def get_produtos(categoria_id: int | None = None, aplicacao_id: int | None = None, busca: str | None = None):
    return produtos(categoria_id, aplicacao_id, busca)

# Recebe uma lista de dois ou três IDs e solicita a comparação ao controlador.
@router.get("/comparar")
def get_comparar(ids: list[int] = Query(..., min_length=2, max_length=3)):
    return comparar(ids)
