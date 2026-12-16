"""Encaminha as operações administrativas ao repositório."""

from src.repositories import admin_repository as repo
from src.repositories import usuarios_repository
from src.repositories.catalogo_repository import listar_produtos


def produtos():
    """Lista produtos para a administração, inclusive os ocultos."""

    return listar_produtos(include_hidden=True, include_inactive_applications=True)


def criar_produto(payload):
    """Encaminha o cadastro de um produto validado.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    return repo.criar_produto(payload.model_dump())


def editar_produto(pid, payload):
    """Encaminha a substituição dos dados de um produto.

    Args:
        pid: Identificador numérico do produto.
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    return repo.editar_produto(pid, payload.model_dump())


def ativar(pid, payload):
    """Encaminha a alteração de visibilidade de um produto.

    Args:
        pid: Identificador numérico do produto.
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    return repo.ativar(pid, payload.ativo)


def criar_categoria(payload):
    """Encaminha o cadastro de uma categoria validada.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    return repo.criar_categoria(payload.model_dump())


def criar_usuario(payload):
    """Encaminha o cadastro de um usuário interno validado.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    return repo.criar_usuario(payload.model_dump())


def equipe():
    """Return the minimum employee fields needed to assign a request."""
    return usuarios_repository.listar_equipe()
