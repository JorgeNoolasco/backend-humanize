# Define os formatos aceitos para o histórico e as respostas da IA.

import re
from typing import Annotated, Literal, Union
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator, model_validator
from src.validators.solicitacao_validator import Relatorio


# Representa uma mensagem do cliente ou da IA com conteúdo limitado.
class HistoricoItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    remetente: Literal["cliente", "ia"]
    conteudo: str = Field(min_length=1, max_length=1000)

    # Substitui caracteres de controle e remove espaços ao redor do conteúdo.
    @field_validator("conteudo", mode="before")
    @classmethod
    def limpar_controles(cls, value):
        if isinstance(value, str):
            return re.sub(r"[\x00-\x1f\x7f]", " ", value).strip()
        return value


# Exige uma lista não vazia de mensagens, com limite total de itens.
class ChatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    historico: list[HistoricoItem] = Field(min_length=1, max_length=17)


# Valida o texto de um turno da sessão.
class MensagemSessao(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    conteudo: str = Field(min_length=1, max_length=1000)

    # Rejeita caracteres de controle no conteúdo.
    @field_validator('conteudo')
    @classmethod
    def sem_controles(cls, value):
        if re.search(r'[\x00-\x1f\x7f]', value):
            raise ValueError('Conteúdo contém caracteres de controle')
        return value


# Valida a escolha entre enviar contato ou descartar a conversa.
class FinalizarSessao(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    descartar: StrictBool = False
    nome_cliente: str | None = Field(default=None, min_length=2, max_length=100)
    telefone: str | None = Field(default=None, pattern=r'^[0-9]{10,11}$')
    aceite_lgpd: StrictBool | None = None

    # Exige dados completos com aceite ou uma solicitação exclusiva de descarte.
    @model_validator(mode='after')
    def validar_opcao(self):
        if self.descartar:
            if self.nome_cliente is not None or self.telefone is not None or self.aceite_lgpd is not None:
                raise ValueError('Não envie contato ao descartar')
        elif not self.nome_cliente or not self.telefone or self.aceite_lgpd is not True:
            raise ValueError('Nome, telefone e aceite são obrigatórios')
        return self


# Valida uma resposta da IA que pede informação adicional.
class Pergunta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pergunta"]
    mensagem: str = Field(min_length=1, max_length=1000)


# Valida uma resposta da IA que solicita atendimento humano.
class Encaminhar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["encaminhar"]
    mensagem: str = Field(min_length=1, max_length=1000)


# Valida uma resposta final que contém um relatório estruturado.
class RespostaRelatorio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["relatorio"]
    mensagem: str = Field(min_length=1, max_length=1000)
    relatorio: Relatorio


RespostaIA = Annotated[Union[Pergunta, Encaminhar, RespostaRelatorio], Field(discriminator="tipo")]
