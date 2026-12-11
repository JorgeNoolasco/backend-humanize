from fastapi import APIRouter, Query
from src.controllers.catalogo_controller import aplicacoes, categorias, produtos, comparar

router = APIRouter()

@router.get("/aplicacoes")
def get_aplicacoes(): return aplicacoes()

@router.get("/categorias")
def get_categorias(): return categorias()

@router.get("/produtos")
def get_produtos(categoria_id: int | None = None, aplicacao_id: int | None = None, busca: str | None = None):
    return produtos(categoria_id, aplicacao_id, busca)

@router.get("/comparar")
def get_comparar(ids: list[int] = Query(..., min_length=2, max_length=3)):
    return comparar(ids)
