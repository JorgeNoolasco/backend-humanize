# Lê as configurações do ambiente e do arquivo .env usando os padrões declarados.

from pydantic_settings import BaseSettings, SettingsConfigDict

# Declara variáveis de ambiente, valores padrão e leitura opcional do arquivo .env.
class Settings(BaseSettings):
    # Ambiente e opções de execução do servidor.
    app_env: str = "development"
    debug: bool = True
    port: int = 8000
    # ATENÇÃO: os valores abaixo são padrões do código inicial e são inseguros
    # para publicação; devem ser substituídos por configuração protegida.
    database_url: str = "postgresql://postgres:postgres@localhost:5432/ecocaixas"
    jwt_secret: str = "CHANGE-ME"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    # A chave, o endpoint e o modelo permitem configurar o provedor de IA.
    ai_api_key: str = ""
    ai_api_url: str = ""
    ai_model: str = ""
    # Origens do navegador e limites simples para chamadas ao chat.
    cors_origins_raw: str = "http://localhost:5500"
    chat_limit_requests: int = 8
    chat_limit_window_seconds: int = 3600
    whatsapp_number: str = ""
    # Variáveis não declaradas no modelo são ignoradas ao ler o .env.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Divide a lista de origens separada por vírgulas e remove espaços vazios.
    @property
    def cors_origins(self):
        return [x.strip() for x in self.cors_origins_raw.split(",") if x.strip()]

# A instância é compartilhada pelos módulos que importam settings.
settings = Settings()
