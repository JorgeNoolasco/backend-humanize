from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    debug: bool = True
    port: int = 8000
    database_url: str = "postgresql://postgres:postgres@localhost:5432/ecocaixas"
    jwt_secret: str = "CHANGE-ME"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    ai_api_key: str = ""
    ai_api_url: str = ""
    ai_model: str = ""
    cors_origins_raw: str = "http://localhost:5500"
    chat_limit_requests: int = 8
    chat_limit_window_seconds: int = 3600
    whatsapp_number: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self):
        return [x.strip() for x in self.cors_origins_raw.split(",") if x.strip()]

settings = Settings()
