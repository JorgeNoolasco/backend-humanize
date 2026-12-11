from pydantic import BaseModel, EmailStr, Field
from typing import Literal

class ProdutoInput(BaseModel):
    categoria_id: int
    nome: str = Field(min_length=2, max_length=150)
    descricao: str | None = None
    imagem_url: str | None = None
    especificacoes: dict = {}

class CategoriaInput(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    descricao: str | None = None

class UsuarioInput(BaseModel):
    nome: str
    email: EmailStr
    senha: str = Field(min_length=12, max_length=128)
    perfil: Literal["admin", "funcionario"] = "funcionario"
