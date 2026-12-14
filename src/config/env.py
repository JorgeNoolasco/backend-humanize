# Carrega e valida as variáveis de configuração antes de iniciar a aplicação.

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Declara os valores lidos do ambiente e do arquivo .env, junto aos padrões permitidos.
class Settings(BaseSettings):
    app_env: str = "development"
    debug: bool = False
    port: int = 8000
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    ai_api_key: str = ""
    ai_api_url: str = ""
    ai_model: str = ""
    ai_timeout_seconds: int = 30
    ai_max_tokens: int = 1000
    ai_temperature: float = 0.2
    ai_json_mode: bool = False
    ai_max_concorrentes: int = Field(default=4, ge=1, le=100)
    ai_catalogo_max_produtos: int = Field(default=8, ge=1, le=50)
    cors_origins: str = "http://localhost:5500"
    chat_max_mensagens_cliente: int = Field(default=8, ge=1, le=8)
    chat_rate_limit_requests: int = 30
    chat_rate_limit_window_seconds: int = 3600
    chat_saudacao: str = "Olá! Como posso ajudar com sua necessidade?"
    chat_sessao_ttl_minutos: int = Field(default=30, ge=1)
    chat_sessao_max_minutos: int = Field(default=120, ge=1)
    chat_sessoes_por_ip_hora: int = Field(default=10, ge=1)
    chat_sessoes_ativas_por_ip: int = Field(default=5, ge=1)
    chat_mensagens_por_ip_hora: int = Field(default=60, ge=1)
    chat_retencao_metadados_dias: int = Field(default=7, ge=1)
    solicitacoes_por_ip_hora: int = Field(default=10, ge=1)
    run_live_ai_tests: bool = False
    login_max_tentativas: int = 5
    login_janela_minutos: int = 15
    whatsapp_number: str = ""
    whatsapp_default_country_code: str = "55"
    enable_docs: bool = True
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Recusa segredos curtos e alguns exemplos de valor sabidamente inadequado.
    @field_validator("jwt_secret")
    @classmethod
    def validar_segredo(cls, value):
        if len(value.strip()) < 32 or any(x in value.lower() for x in ("change-me", "changeme", "placeholder")):
            raise ValueError("JWT_SECRET deve ser um segredo não padronizado com pelo menos 32 caracteres")
        return value

    # Exige uma URL de banco preenchida, sem tentar abrir a conexão aqui.
    @field_validator("database_url")
    @classmethod
    def validar_banco(cls, value):
        if not value.strip():
            raise ValueError("DATABASE_URL é obrigatória")
        return value

    # Restringe a assinatura e a verificação dos JWTs ao algoritmo HS256.
    @field_validator("jwt_algorithm")
    @classmethod
    def validar_algoritmo(cls, value):
        if value != "HS256":
            raise ValueError("JWT_ALGORITHM deve ser HS256")
        return value

    # Converte a lista separada por vírgulas e rejeita curinga com credenciais.
    @property
    def origens_cors(self):
        origins = [x.strip() for x in self.cors_origins.split(",") if x.strip()]
        if "*" in origins:
            raise ValueError("CORS_ORIGINS não pode conter *")
        return origins


settings = Settings()
