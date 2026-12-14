# Define o formato de entrada do login.

from pydantic import BaseModel, EmailStr, Field

# Exige e-mail válido e senha com tamanho entre oito e 128 caracteres.
class LoginInput(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)
