"""Valida a saída não confiável do modelo antes de persistir qualquer dado."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Finalidade = Literal['ventilacao_acabamento', 'drenagem', 'esgoto', 'eletrica', 'outro']


# Limita os tipos e tamanhos dos dados extraídos pela IA.
class DadosIA(BaseModel):
    model_config = ConfigDict(extra='ignore')
    finalidade: Finalidade | None = None
    finalidade_descricao: str | None = Field(default=None, max_length=500)
    largura_cm: float | None = Field(default=None, gt=0, le=10000)
    comprimento_cm: float | None = Field(default=None, gt=0, le=10000)
    altura_cm: float | None = Field(default=None, gt=0, le=10000)
    local_instalacao: str | None = Field(default=None, max_length=500)
    produtos_relacionados: list[int] = Field(default_factory=list, max_length=20)
    sob_medida: bool | None = None


# Valida o texto, os dados extraídos e os indicadores de encerramento.
class RespostaIA(BaseModel):
    model_config = ConfigDict(extra='ignore')
    mensagem: str = Field(min_length=1, max_length=1000)
    dados: DadosIA = Field(default_factory=DadosIA)
    resumo_parcial: str | None = Field(default=None, max_length=2000)
    informacoes_pendentes: list[str] = Field(default_factory=list, max_length=10)
    triagem_concluida: bool = False
    precisa_atendente: bool = False
