# Define o formato da mensagem atual e do histórico aceito pelo chat.

from pydantic import BaseModel, Field
from typing import Literal

# Representa uma mensagem anterior pelo papel user ou assistant e pelo conteúdo.
class HistoricoItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

# Recebe a mensagem atual e até oito itens do histórico reenviado pelo cliente.
class ChatInput(BaseModel):
    # O limite é de oito itens totais no histórico, somando usuário e assistente.
    mensagem: str = Field(min_length=1, max_length=2000)
    historico: list[HistoricoItem] = Field(default_factory=list, max_length=8)
