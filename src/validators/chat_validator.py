"""Define entradas para consentimento, contato e mensagens do chat."""

from pydantic import BaseModel, Field, StrictBool, EmailStr
from src.validators.solicitacao_validator import SolicitacaoInput


class Consentimento(BaseModel):
    """Exige um valor booleano estrito para a decisão de consentimento."""

    consentimento: StrictBool


class Contato(BaseModel):
    """Reúne os dados de contato coletados durante uma sessão."""

    nome_cliente: str = Field(min_length=2, max_length=120)
    telefone: str = Field(min_length=10, max_length=24)
    email: EmailStr | None = None

    def validar_contato(self):
        """Reutiliza a validação de solicitação para os dados de contato.

        Returns:
            Dicionário contendo nome, telefone e e-mail validados.
        """

        # Reutiliza a mesma validação do formulário de solicitação para o contato.
        return SolicitacaoInput(
            nome_cliente=self.nome_cliente,
            telefone=self.telefone,
            email=self.email,
            consentimento_dados=True,
        ).model_dump(include={"nome_cliente", "telefone", "email"})


class Mensagem(BaseModel):
    """Limita o conteúdo de uma mensagem enviada ao chatbot."""

    mensagem: str = Field(min_length=1, max_length=2000)
