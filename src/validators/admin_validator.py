# Define e valida os dados recebidos nas operações administrativas.

from pydantic import BaseModel, EmailStr, Field
from typing import Literal

# Define categoria, nome, descrição, URL de imagem e especificações do produto.
class ProdutoInput(BaseModel):
    # Field aplica o comprimento permitido ao nome; outros campos são opcionais.
    categoria_id: int
    nome: str = Field(min_length=2, max_length=150)
    descricao: str | None = None
    imagem_url: str | None = None
    especificacoes: dict = {}

# Limita os campos recebidos para uma categoria.
class CategoriaInput(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    descricao: str | None = None

# Exige e-mail válido e senha com pelo menos doze caracteres para criar usuário.
class UsuarioInput(BaseModel):
    # EmailStr valida o formato e Literal restringe os perfis possíveis.
    nome: str
    email: EmailStr
    senha: str = Field(min_length=12, max_length=128)
    perfil: Literal["admin", "funcionario"] = "funcionario"
