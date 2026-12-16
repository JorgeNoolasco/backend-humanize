"""Define os modelos de entrada das operações administrativas."""

from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class ProdutoInput(BaseModel):
    """Valida os campos usados para cadastrar ou substituir um produto."""

    categoria_id: int = Field(gt=0)
    slug: str = Field(
        min_length=1, max_length=150, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )
    nome: str = Field(min_length=2, max_length=150)
    descricao: str | None = None
    imagem_url: str | None = None
    imagem_medidas: str | None = None
    resumo_card: str | None = None
    fotos: Any = Field(default_factory=list)
    volume_l: Any = None
    capacidade: Any = None
    medidas: Any = None
    medida_cm: str | None = None
    peso_aprox_kg: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    tamanhos: Any = None
    opcoes: Any = None
    # Os campos estruturados preservam os formatos enviados pelo catálogo.
    especificacoes: Any = Field(default_factory=dict)
    ordem: int = 0
    ativo: bool = True
    aplicacao_ids: list[int] = Field(default_factory=list, max_length=100)
    remover_aplicacao_ids: list[int] = Field(default_factory=list, max_length=100)


class ProdutoPatch(BaseModel):
    """Valida a alteração do indicador de visibilidade de um produto."""

    ativo: bool


class CategoriaInput(BaseModel):
    """Valida os dados administrativos de uma categoria."""

    nome: str = Field(min_length=2, max_length=100)
    descricao: str | None = None
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class UsuarioInput(BaseModel):
    """Valida os dados de um usuário interno criado por um administrador."""

    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    # A senha só é aceita dentro do comprimento definido e será armazenada como hash.
    senha: str = Field(min_length=12, max_length=128)
    perfil: Literal["admin", "funcionario"] = "funcionario"
