"""Define os dados exigidos no login de usuário interno."""

# Define o formato de entrada do login.

from pydantic import BaseModel, EmailStr, Field


# Exige e-mail válido e senha com tamanho entre oito e 128 caracteres.
class LoginInput(BaseModel):
    """Valida o e-mail e a senha recebidos no login."""

    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)
