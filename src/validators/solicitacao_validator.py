# Define os campos aceitos no formulário de solicitação.

from pydantic import BaseModel, Field, EmailStr

# Define nome, telefone, e-mail opcional, mensagem inicial e indicador de consentimento.
class SolicitacaoInput(BaseModel):
    # Esta versão limita o comprimento do telefone, mas não exige somente dígitos.
    nome_cliente: str = Field(min_length=2, max_length=120)
    telefone: str = Field(min_length=10, max_length=20)
    email: EmailStr | None = None
    mensagem_inicial: str = Field(min_length=5, max_length=3000)
    # A presença do booleano é obrigatória; não há aqui regra que exija valor True.
    consentimento_dados: bool
