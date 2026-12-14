# Define os formatos e regras de validação de solicitações e relatórios.

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator, model_validator

Tipo = Literal["ventilacao_acabamento", "drenagem", "esgoto", "eletrica", "outro"]
Status = Literal["nova", "em_atendimento", "aguardando_cliente", "concluida", "cancelada"]


# Base dos modelos de entrada que impede campos adicionais e remove espaços externos.
class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# Estrutura os dados da triagem com valores padrão e limites de tamanho.
class Relatorio(Entrada):
    resumo: str = Field(default="Não informado", max_length=2000)
    necessidade: str = Field(default="Não informado", max_length=1000)
    tipo_solicitacao: Tipo = "outro"
    medidas_informadas: str = Field(default="Não informado", max_length=1000)
    local_instalacao: str = Field(default="Não informado", max_length=1000)
    circulacao: str = Field(default="Não informado", max_length=1000)
    produtos_interesse: list[int] = Field(default_factory=list, max_length=50)
    sob_medida: bool = False
    informacoes_pendentes: list[str] = Field(default_factory=list, max_length=10)
    encaminhar_funcionario: bool = True

    # Rejeita pendências vazias ou com texto acima do tamanho permitido.
    @field_validator("informacoes_pendentes")
    @classmethod
    def validar_pendencias(cls, value):
        if any(not item.strip() or len(item) > 500 for item in value):
            raise ValueError("Pendência inválida")
        return value


# Define as dimensões opcionais do relatório em centímetros.
class Medidas(Entrada):
    largura_cm: float | None = Field(default=None, gt=0, le=10000)
    comprimento_cm: float | None = Field(default=None, gt=0, le=10000)
    altura_cm: float | None = Field(default=None, gt=0, le=10000)


# Valida o relatório estruturado do contrato v0.2.
class RelatorioV2(Entrada):
    resumo: str | None = Field(default=None, max_length=2000)
    finalidade: str | None = Field(default=None, max_length=500)
    medidas_informadas: Medidas = Field(default_factory=Medidas)
    local_instalacao: str | None = Field(default=None, max_length=1000)
    produtos_relacionados: list[int] = Field(default_factory=list, max_length=50)
    sob_medida: bool | None = None
    informacoes_pendentes: list[str] = Field(default_factory=list, max_length=10)
    validacao_tecnica_necessaria: bool = True
    encaminhar_atendente: bool = True

    # Limita o tamanho e impede textos vazios nas pendências.
    @field_validator('informacoes_pendentes')
    @classmethod
    def pendencias_validas(cls, value):
        if any(not item.strip() or len(item) > 500 for item in value):
            raise ValueError('Pendência inválida')
        return value


# Exige nome, telefone, consentimento e relatório para criar uma solicitação.
class SolicitacaoInput(Entrada):
    nome_cliente: str = Field(min_length=2, max_length=100)
    telefone: str = Field(pattern=r"^[0-9]{10,11}$")
    aceite_lgpd: StrictBool
    relatorio: Relatorio | RelatorioV2

    # Aceita somente o booleano verdadeiro como consentimento.
    @field_validator("aceite_lgpd")
    @classmethod
    def validar_aceite(cls, value):
        if value is not True:
            raise ValueError("Aceite obrigatório")
        return value


# Define os campos opcionais que podem ser corrigidos no atendimento.
class SolicitacaoPatch(Entrada):
    status: Status | None = None
    sob_medida: bool | None = None

    # Exige pelo menos um dos campos de atualização na solicitação.
    @model_validator(mode="after")
    def obrigatorio(self):
        if self.status is None and self.sob_medida is None:
            raise ValueError("Informe ao menos um campo")
        return self
