"""Lê e valida as configurações do ambiente de execução."""

# O Pydantic lê variáveis de ambiente e valida a configuração antes do uso.
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Reúne e valida as variáveis usadas para configurar a aplicação."""

    # O arquivo .env é opcional e não faz parte do código versionado.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    # Esses campos identificam o ambiente e as opções gerais da aplicação.
    app_env: str = "development"
    vercel: str = ""
    vercel_env: str = ""
    app_name: str = "Humanize"
    debug: bool = False
    port: int = 8000
    # A URL principal atende às requisições; a direta é usada por operações administrativas.
    database_url: str = ""
    database_url_unpooled: str = ""
    database_connect_timeout: int = 5
    database_statement_timeout_ms: int = 5000
    # A chave JWT deve ser fornecida fora do repositório.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    # A IA permanece desligada por padrão e exige configuração explícita.
    ai_enabled: bool = False
    ai_provider: str = "openai_compatible"
    ai_allowed_hosts: str = ""
    ai_api_base_url: str = ""
    ai_api_url: str = ""
    ai_api_key: str = ""
    ai_model: str = ""
    ai_timeout_seconds: float = 20
    ai_max_retries: int = 1
    ai_max_tokens: int = 1000
    ai_temperature: float = 0.2
    ai_response_format: str = "json_object"
    # Os limites e prazos de sessão são configuráveis dentro das regras de validação.
    chat_max_messages: int = 8
    chat_processing_lease_seconds: int = 90
    chat_early_handoff_enabled: bool = False
    chat_session_ttl_minutes: int = 30
    chat_rate_limit_per_hour: int = 30
    login_rate_limit_per_hour: int = 30
    trust_vercel_forwarded_ip: bool = False
    solicitacao_rate_limit_per_hour: int = 5
    chat_contact_stage: str = "before_ai"
    # A versão do aviso permite registrar qual texto de privacidade foi aceito.
    privacy_filter_enabled: bool = True
    privacy_notice_version: str = "1.0"
    # A integração da empresa é opcional e separada do contato com o cliente.
    whatsapp_number: str = ""
    whatsapp_empresa_enabled: bool = False
    # A lista CORS é restritiva; o segredo de limpeza protege a rotina interna.
    cors_origins: str = ""
    cron_secret: str = ""
    log_level: str = "INFO"
    docs_enabled: bool = True

    @property
    def origins(self):
        """Separa as origens CORS configuradas por vírgulas.

        Returns:
            Lista de origens CORS sem espaços excedentes.
        """

        return [s.strip() for s in self.cors_origins.split(",") if s.strip()]

    @model_validator(mode="after")
    def validate_settings(self):
        """Rejeita combinações de configuração incompatíveis ou inseguras.

        Returns:
            A própria configuração validada.
        """

        from urllib.parse import urlparse

        # Na Vercel, a variável do ambiente implantado tem prioridade sobre APP_ENV.
        effective_env = (self.vercel_env or self.app_env).lower()
        if self.vercel and not self.vercel_env:
            raise ValueError("VERCEL_ENV é obrigatório na Vercel")
        if effective_env not in ("development", "preview", "production"):
            raise ValueError("Ambiente inválido")
        if (
            self.chat_processing_lease_seconds
            <= self.ai_timeout_seconds * (self.ai_max_retries + 1) + 10
        ):
            raise ValueError(
                "Prazo de processamento incompatível com os timeouts de IA"
            )
        if self.ai_timeout_seconds * (self.ai_max_retries + 1) > 45:
            raise ValueError("Tempo total de IA excede o orçamento da função")
        if self.jwt_algorithm != "HS256":
            raise ValueError("Somente HS256 é suportado")
        if "*" in self.origins:
            raise ValueError("CORS universal não é permitido")
        if self.chat_contact_stage not in ("before_ai", "after_ai"):
            raise ValueError("CHAT_CONTACT_STAGE inválido")
        if (
            not 1 <= self.chat_max_messages <= 8
            or self.chat_session_ttl_minutes <= 0
            or self.chat_processing_lease_seconds <= 0
        ):
            raise ValueError("Limites de chat inválidos")
        if (
            self.ai_max_retries < 0
            or self.ai_max_retries > 2
            or not 0 < self.ai_timeout_seconds <= 30
        ):
            raise ValueError("Limites de IA inválidos")
        # Só é possível habilitar a IA com chave, modelo e destino configurados.
        if self.ai_enabled and (
            not self.ai_api_key
            or not self.ai_model
            or not (self.ai_api_url or self.ai_api_base_url)
        ):
            raise ValueError("Configuração de IA incompleta")
        if self.ai_enabled:
            if not self.privacy_filter_enabled:
                raise ValueError("Filtro de privacidade obrigatório")
            if (
                self.ai_provider != "openai_compatible"
                or self.ai_response_format not in ("", "json_object")
            ):
                raise ValueError("Provedor ou formato de IA inválido")
            url = self.ai_api_url or self.ai_api_base_url
            parsed = urlparse(url)
            # A allowlist restringe os destinos HTTPS aceitos na configuração.
            allowed = {
                h.strip().lower() for h in self.ai_allowed_hosts.split(",") if h.strip()
            }
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.fragment
                or parsed.hostname.lower() not in allowed
            ):
                raise ValueError("URL de IA deve pertencer à allowlist HTTPS")
        if effective_env in ("production", "preview"):
            from urllib.parse import urlparse, parse_qs

            if (
                self.debug
                or len(self.jwt_secret) < 32
                or self.jwt_secret == "CHANGE-ME"
                or not self.database_url
            ):
                raise ValueError("Configuração de ambiente insegura")
            # Em Preview e Production, exige TLS com verificação de certificado.
            ssl = parse_qs(urlparse(self.database_url).query).get("sslmode", [""])[0]
            if ssl not in ("verify-full", "verify-ca"):
                raise ValueError("DATABASE_URL requer sslmode=verify-full ou verify-ca")
            if self.ai_enabled and not self.privacy_filter_enabled:
                raise ValueError("Filtro de privacidade obrigatório")
        return self


settings = Settings()
