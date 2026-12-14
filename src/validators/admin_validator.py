from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from urllib.parse import urlsplit


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Caracteristica(Entrada):
    nome: str = Field(min_length=1, max_length=100)
    valor: str = Field(min_length=1, max_length=500)


class ProdutoInput(Entrada):
    categoria_id: int = Field(gt=0)
    nome: str = Field(min_length=2, max_length=150)
    descricao: str = Field(default="", max_length=5000)
    medidas: str = Field(default="Não informado", max_length=500)
    imagem: str | None = Field(default=None, max_length=2048)
    caracteristicas: list[Caracteristica] = Field(default_factory=list, max_length=50)
    aplicacoes: list[int] = Field(default_factory=list, max_length=50)
    ativo: bool = True

    @field_validator("imagem")
    @classmethod
    def validar_imagem(cls, value):
        if value:
            url = urlsplit(value)
            if not ((url.scheme in ("http", "https") and url.netloc) or (value.startswith("/") and not value.startswith("//"))):
                raise ValueError("Imagem deve ser URL HTTP(S) ou caminho relativo")
        return value


class CategoriaInput(Entrada):
    nome: str = Field(min_length=2, max_length=100)
    descricao: str = Field(default="", max_length=2000)


class UsuarioInput(Entrada):
    nome: str = Field(min_length=2, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=12, max_length=128)
    perfil: Literal["admin", "funcionario"] = "funcionario"
