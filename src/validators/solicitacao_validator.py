from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Tipo = Literal["ventilacao_acabamento", "drenagem", "esgoto", "eletrica", "outro"]
Status = Literal["nova", "em_atendimento", "aguardando_cliente", "concluida", "cancelada"]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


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

    @field_validator("informacoes_pendentes")
    @classmethod
    def validar_pendencias(cls, value):
        if any(not item.strip() or len(item) > 500 for item in value):
            raise ValueError("Pendência inválida")
        return value


class SolicitacaoInput(Entrada):
    nome_cliente: str = Field(min_length=2, max_length=100)
    telefone: str = Field(pattern=r"^[0-9]{10,11}$")
    aceite_lgpd: Literal[True]
    relatorio: Relatorio


class SolicitacaoPatch(Entrada):
    status: Status | None = None
    sob_medida: bool | None = None

    @model_validator(mode="after")
    def obrigatorio(self):
        if self.status is None and self.sob_medida is None:
            raise ValueError("Informe ao menos um campo")
        return self
