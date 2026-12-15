"""Valida solicitações de catálogo e consulta produtos."""

from src.repositories import catalogo_repository as repo
from src.utils.app_error import AppError


def aplicacoes():
    """Lista as aplicações disponíveis no catálogo."""

    return repo.listar_aplicacoes()


def categorias():
    """Lista as categorias disponíveis no catálogo."""

    return repo.listar_categorias()


def produtos(
    categoria_id=None,
    aplicacao_id=None,
    busca=None,
    categoria=None,
    aplicacao=None,
    include_hidden=False,
):
    """Encaminha os filtros para a busca de produtos.

    Args:
        categoria_id: Identificador opcional de categoria.
        aplicacao_id: Identificador opcional de aplicação.
        busca: Texto opcional para filtrar nome ou descrição.
        categoria: Slug opcional da categoria.
        aplicacao: Slug opcional da aplicação.
        include_hidden: Inclui produtos ocultos quando verdadeiro.
    """

    return repo.listar_produtos(
        categoria_id, aplicacao_id, busca, categoria, aplicacao, include_hidden
    )


def comparar(produtos, ids):
    """Valida a quantidade, identidade e categoria dos produtos comparados.

    Args:
        produtos: Referências dos produtos informados para comparação.
        ids: Identificadores informados para a operação.
    """

    # A comparação aceita slugs separados por vírgulas ou uma lista de IDs.
    refs = (
        [x.strip() for x in produtos.split(",")]
        if produtos is not None
        else [str(x) for x in (ids or [])]
    )
    # Rejeita quantidades inválidas e referências repetidas antes da consulta.
    if len(refs) not in (2, 3) or len(set(refs)) != len(refs) or not all(refs):
        raise AppError(
            "Selecione dois ou três produtos distintos.", 422, "COMPARACAO_INVALIDA"
        )
    # Cada referência é resolvida pelo catálogo, que retorna somente produtos ativos.
    itens = [repo.buscar_produto(x) for x in refs]
    if any(x is None for x in itens):
        raise AppError("Produto não encontrado.", 404, "PRODUTO_NAO_ENCONTRADO")
    if (
        len({x["id"] for x in itens}) != len(itens)
        or len({x["categoria_id"] for x in itens}) != 1
        or itens[0]["categoria_id"] is None
    ):
        raise AppError(
            "Produtos devem ser distintos e da mesma categoria.",
            422,
            "COMPARACAO_INVALIDA",
        )
    return itens


def produto(slug):
    """Busca um produto ativo ou informa que ele não existe.

    Args:
        slug: Identificador textual usado no catálogo.
    """

    item = repo.buscar_produto(slug)
    if not item:
        raise AppError("Produto não encontrado.", 404, "PRODUTO_NAO_ENCONTRADO")
    return item
