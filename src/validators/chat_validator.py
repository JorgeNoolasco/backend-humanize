"""Define entradas para consentimento, contato e mensagens do chat."""

from pydantic import BaseModel, Field, StrictBool, EmailStr
from src.validators.solicitacao_validator import NomeCliente, Telefone


class Consentimento(BaseModel):
    """Exige um valor booleano estrito para a decisão de consentimento."""

    consentimento: StrictBool


class Contato(BaseModel):
    """Reúne os dados de contato coletados durante uma sessão."""

    nome_cliente: NomeCliente
    telefone: Telefone
    email: EmailStr | None = None


class Mensagem(BaseModel):
    """Limita o conteúdo de uma mensagem enviada ao chatbot."""

    mensagem: str = Field(min_length=1, max_length=2000)
