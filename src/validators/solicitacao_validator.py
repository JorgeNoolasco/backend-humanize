"""Valida o cadastro e a atualização de solicitações."""

from typing import Annotated, Literal
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    EmailStr,
    StrictBool,
    field_validator,
    StringConstraints,
    model_validator,
)
from src.services.whatsapp_service import normalizar_telefone


def _validar_nome(valor: str) -> str:
    valor = " ".join(valor.split())
    if len(valor) < 2 or not any(c.isalpha() for c in valor):
        raise ValueError("Nome inválido")
    return valor


def _validar_telefone(valor: str) -> str:
    if not normalizar_telefone(valor):
        raise ValueError("Telefone inválido")
    return valor


NomeCliente = Annotated[
    str, StringConstraints(min_length=2, max_length=120), AfterValidator(_validar_nome)
]
Telefone = Annotated[
    str,
    StringConstraints(min_length=10, max_length=24),
    AfterValidator(_validar_telefone),
]


class SolicitacaoInput(BaseModel):
    """Valida os dados para criar uma solicitação."""

    # O contato direto é opcional quando a solicitação usa uma sessão válida.
    nome_cliente: NomeCliente | None = None
    telefone: Telefone | None = None
    email: EmailStr | None = None
    mensagem_inicial: str | None = Field(default=None, max_length=3000)
    consentimento_dados: StrictBool
    sessao_id: str | None = None
    sessao_token: str | None = None

    @field_validator("consentimento_dados")
    @classmethod
    def consentimento_obrigatorio(cls, valor):
        """Aceita apenas o consentimento booleano explícito."""

        if valor is not True:
            raise ValueError("Consentimento é obrigatório")
        return valor

    @model_validator(mode="after")
    def contato_ou_sessao(self):
        """Exige contato direto ou o par completo de credenciais de sessão.

        Returns:
            O próprio modelo depois das verificações.
        """

        # O identificador e a credencial devem ser enviados juntos.
        if bool(self.sessao_id) != bool(self.sessao_token):
            raise ValueError("Credenciais de sessão incompletas")
        if not self.sessao_id and (not self.nome_cliente or not self.telefone):
            raise ValueError("Contato obrigatório")
        return self


class SolicitacaoPatch(BaseModel):
    """Restringe as alterações administrativas permitidas em uma solicitação."""

    status: Literal["nova", "em_atendimento", "concluida", "cancelada"] | None = None
    sob_medida: StrictBool | None = None
    responsavel_id: int | None = Field(default=None, gt=0)
