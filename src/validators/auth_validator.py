# Define o formato de entrada do login.

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Exige e-mail e senha no corpo do login e rejeita campos adicionais.
class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)
