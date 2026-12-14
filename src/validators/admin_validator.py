# Define e valida os dados recebidos nas operações administrativas.

from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from urllib.parse import urlsplit


# Modelo base que rejeita campos extras e remove espaços nas extremidades dos textos.
class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# Representa uma característica do produto com nome e valor limitados.
class Caracteristica(Entrada):
    nome: str = Field(min_length=1, max_length=100)
    valor: str = Field(min_length=1, max_length=500)


# Define os campos e limites aceitos na criação ou edição de produto.
class ProdutoInput(Entrada):
    categoria_id: int = Field(gt=0)
    nome: str = Field(min_length=2, max_length=150)
    descricao: str = Field(default="", max_length=5000)
    medidas: str = Field(default="Não informado", max_length=500)
    imagem: str | None = Field(default=None, max_length=2048)
    caracteristicas: list[Caracteristica] = Field(default_factory=list, max_length=50)
    aplicacoes: list[int] = Field(default_factory=list, max_length=50)
    ativo: bool = True

    # Aceita apenas URLs HTTP(S) com host ou caminhos locais iniciados por uma barra.
    @field_validator("imagem")
    @classmethod
    def validar_imagem(cls, value):
        if value:
            url = urlsplit(value)
            if not ((url.scheme in ("http", "https") and url.netloc) or (value.startswith("/") and not value.startswith("//"))):
                raise ValueError("Imagem deve ser URL HTTP(S) ou caminho relativo")
        return value


# Limita os campos recebidos para uma categoria.
class CategoriaInput(Entrada):
    nome: str = Field(min_length=2, max_length=100)
    descricao: str = Field(default="", max_length=2000)


# Valida nome, e-mail, tamanho da senha e perfil do novo usuário.
class UsuarioInput(Entrada):
    nome: str = Field(min_length=2, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=12, max_length=128)
    perfil: Literal["admin", "funcionario"] = "funcionario"
