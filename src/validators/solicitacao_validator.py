from pydantic import BaseModel, Field, EmailStr

class SolicitacaoInput(BaseModel):
    nome_cliente: str = Field(min_length=2, max_length=120)
    telefone: str = Field(min_length=10, max_length=20)
    email: EmailStr | None = None
    mensagem_inicial: str = Field(min_length=5, max_length=3000)
    consentimento_dados: bool
