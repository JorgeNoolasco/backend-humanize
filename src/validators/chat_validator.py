import re
from typing import Annotated, Literal, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator
from src.validators.solicitacao_validator import Relatorio


class HistoricoItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    remetente: Literal["cliente", "ia"]
    conteudo: str = Field(min_length=1, max_length=1000)

    @field_validator("conteudo", mode="before")
    @classmethod
    def limpar_controles(cls, value):
        if isinstance(value, str):
            return re.sub(r"[\x00-\x1f\x7f]", " ", value).strip()
        return value


class ChatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    historico: list[HistoricoItem] = Field(min_length=1, max_length=17)


class Pergunta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pergunta"]
    mensagem: str = Field(min_length=1, max_length=1000)


class Encaminhar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["encaminhar"]
    mensagem: str = Field(min_length=1, max_length=1000)


class RespostaRelatorio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["relatorio"]
    mensagem: str = Field(min_length=1, max_length=1000)
    relatorio: Relatorio


RespostaIA = Annotated[Union[Pergunta, Encaminhar, RespostaRelatorio], Field(discriminator="tipo")]
