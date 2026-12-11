from pydantic import BaseModel, Field
from typing import Literal

class HistoricoItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

class ChatInput(BaseModel):
    mensagem: str = Field(min_length=1, max_length=2000)
    historico: list[HistoricoItem] = Field(default_factory=list, max_length=8)
