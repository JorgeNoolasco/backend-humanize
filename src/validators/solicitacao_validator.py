"""Valida o cadastro e a atualização de solicitações."""

from typing import Literal
from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    StrictBool,
    field_validator,
    model_validator,
)
from src.services.whatsapp_service import normalizar_telefone


class SolicitacaoInput(BaseModel):
    """Valida consentimento e dados para criar uma solicitação."""

    # O contato direto é opcional quando a solicitação usa uma sessão válida.
    nome_cliente: str | None = Field(default=None, min_length=2, max_length=120)
    telefone: str | None = Field(default=None, min_length=10, max_length=24)
    email: EmailStr | None = None
    mensagem_inicial: str | None = Field(default=None, max_length=3000)
    # O tipo estrito impede interpretar texto ou números como consentimento booleano.
    consentimento_dados: StrictBool
    sessao_id: str | None = None
    sessao_token: str | None = None

    @field_validator("nome_cliente")
    @classmethod
    def nome_valido(cls, v):
        """Normaliza espaços e rejeita nomes sem letras suficientes.

        Args:
            v: Valor recebido pelo validador.
        """

        if v is None:
            return None
        v = " ".join(v.split())
        if len(v) < 2 or not any(c.isalpha() for c in v):
            raise ValueError("Nome inválido")
        return v

    @field_validator("consentimento_dados")
    @classmethod
    def consentimento_obrigatorio(cls, v):
        """Rejeita qualquer valor de consentimento diferente de verdadeiro.

        Args:
            v: Valor recebido pelo validador.
        """

        if v is not True:
            raise ValueError("Consentimento é obrigatório")
        return v

    @field_validator("telefone")
    @classmethod
    def telefone_valido(cls, v):
        """Rejeita telefones fora da estrutura brasileira aceita.

        Args:
            v: Valor recebido pelo validador.
        """

        if v is None:
            return None
        if not normalizar_telefone(v):
            raise ValueError("Telefone inválido")
        return v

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

    status: (
        Literal[
            "nova", "em_atendimento", "aguardando_cliente", "concluida", "cancelada"
        ]
        | None
    ) = None
    sob_medida: StrictBool | None = None
    responsavel_id: int | None = Field(default=None, gt=0)
