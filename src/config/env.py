"""Lê e valida as configurações do ambiente de execução."""

import logging

# O Pydantic lê variáveis de ambiente e valida a configuração antes do uso.
import certifi
from pydantic import ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfiguracaoInvalida(ValueError):
    """Identifica mensagens de validação fixas e seguras para os logs."""


def adaptar_url_neon(url: str) -> str:
    """Ativa a verificação de identidade TLS nas URLs padrão do Neon."""

    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    url = url.strip()
    if not url:
        return url
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if not host.lower().endswith(".neon.tech"):
            return url
        if parsed.scheme not in ("postgresql", "postgres") or parsed.fragment:
            raise ConfiguracaoInvalida("URI do Neon inválida")
        pares = parse_qsl(parsed.query, keep_blank_values=True)
        # Impede que parametros de conexao na query substituam o servidor da URI.
        if any(k in ("host", "hostaddr", "service", "servicefile") for k, _ in pares):
            raise ConfiguracaoInvalida("URI do Neon contém destino alternativo")
        modos = [v for k, v in pares if k == "sslmode"]
        certificados = [v for k, v in pares if k == "sslrootcert"]
        if modos not in (["require"], ["verify-full"]):
            raise ConfiguracaoInvalida(
                "URI do Neon requer um unico sslmode=require ou verify-full"
            )
        if len(certificados) > 1 or certificados == [""]:
            raise ConfiguracaoInvalida("URI do Neon possui sslrootcert inválido")
        pares = [(k, "verify-full" if k == "sslmode" else v) for k, v in pares]
        if not certificados or certificados == ["system"]:
            # Usa um arquivo de CAs disponível também no runtime da Vercel.
            pares = [(k, v) for k, v in pares if k != "sslrootcert"]
            pares.append(("sslrootcert", certifi.where()))
        return urlunsplit(parsed._replace(query=urlencode(pares)))
    except ConfiguracaoInvalida:
        raise
    except ValueError:
        raise ConfiguracaoInvalida("URI de banco inválida") from None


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
    ai_temperature: float = 0.5
    ai_response_format: str = "json_object"
    # Os limites e prazos de sessão são configuráveis dentro das regras de validação.
    chat_max_messages: int = 8
    chat_processing_lease_seconds: int = 90
    chat_early_handoff_enabled: bool = True
    chat_session_ttl_minutes: int = 30
    chat_rate_limit_per_hour: int = 30
    login_rate_limit_per_hour: int = 30
    trust_vercel_forwarded_ip: bool = False
    # O campo geral permanece como compatibilidade temporaria com implantacoes antigas.
    solicitacao_rate_limit_per_hour: int | None = None
    solicitacao_rate_limit_development_per_hour: int = 100
    solicitacao_rate_limit_preview_per_hour: int = 20
    solicitacao_rate_limit_production_per_hour: int = 20
    chat_contact_stage: str = "before_ai"
    # A integração de IA exige o filtro de privacidade.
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

    @field_validator("database_url", "database_url_unpooled")
    @classmethod
    def preparar_url_banco(cls, url):
        return adaptar_url_neon(url)

    @property
    def limite_solicitacoes_por_hora(self):
        """Resolve o limite pelo ambiente e honra configuracoes explicitamente definidas."""
        ambiente = (self.vercel_env or self.app_env).lower()
        campo = {
            "development": "solicitacao_rate_limit_development_per_hour",
            "preview": "solicitacao_rate_limit_preview_per_hour",
            "production": "solicitacao_rate_limit_production_per_hour",
        }[ambiente]
        if campo in self.model_fields_set:
            return getattr(self, campo)
        if "solicitacao_rate_limit_per_hour" in self.model_fields_set:
            return self.solicitacao_rate_limit_per_hour
        return getattr(self, campo)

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
            raise ConfiguracaoInvalida("VERCEL_ENV é obrigatório na Vercel")
        if effective_env not in ("development", "preview", "production"):
            raise ConfiguracaoInvalida("APP_ENV ou VERCEL_ENV inválido")
        if (
            self.chat_processing_lease_seconds
            <= self.ai_timeout_seconds * (self.ai_max_retries + 1) + 10
        ):
            raise ConfiguracaoInvalida(
                "Prazo de processamento incompatível com os timeouts de IA"
            )
        if self.ai_timeout_seconds * (self.ai_max_retries + 1) > 45:
            raise ConfiguracaoInvalida("Tempo total de IA excede o orçamento da função")
        if self.jwt_algorithm != "HS256":
            raise ConfiguracaoInvalida("Somente HS256 é suportado")
        if "*" in self.origins:
            raise ConfiguracaoInvalida("CORS universal não é permitido")
        if self.chat_contact_stage not in ("before_ai", "after_ai"):
            raise ConfiguracaoInvalida("CHAT_CONTACT_STAGE inválido")
        if not self.privacy_notice_version.strip() or len(self.privacy_notice_version) > 32:
            raise ConfiguracaoInvalida("PRIVACY_NOTICE_VERSION inválida")
        limites_solicitacao = (
            self.solicitacao_rate_limit_development_per_hour,
            self.solicitacao_rate_limit_preview_per_hour,
            self.solicitacao_rate_limit_production_per_hour,
        )
        if any(limite <= 0 for limite in limites_solicitacao) or (
            self.solicitacao_rate_limit_per_hour is not None
            and self.solicitacao_rate_limit_per_hour <= 0
        ):
            raise ConfiguracaoInvalida("Limite de solicitacoes invalido")
        if (
            not 1 <= self.chat_max_messages <= 8
            or self.chat_session_ttl_minutes <= 0
            or self.chat_processing_lease_seconds <= 0
        ):
            raise ConfiguracaoInvalida("Limites de chat inválidos")
        if (
            self.ai_max_retries < 0
            or self.ai_max_retries > 2
            or not 0 < self.ai_timeout_seconds <= 30
        ):
            raise ConfiguracaoInvalida("Limites de IA inválidos")
        if not 1 <= self.ai_max_tokens <= 8192 or not 0 <= self.ai_temperature <= 2:
            raise ConfiguracaoInvalida("AI_MAX_TOKENS ou AI_TEMPERATURE inválido")
        # Só é possível habilitar a IA com chave, modelo e destino configurados.
        if self.ai_enabled and (
            not self.ai_api_key.strip()
            or self.ai_api_key.strip() == "SUA_CHAVE_DA_GROQ"
            or not self.ai_model
            or not (self.ai_api_url or self.ai_api_base_url)
        ):
            raise ConfiguracaoInvalida(
                "AI_API_KEY, AI_MODEL e URL de IA são obrigatórios com AI_ENABLED=true"
            )
        if self.ai_enabled:
            if not self.privacy_filter_enabled:
                raise ConfiguracaoInvalida(
                    "PRIVACY_FILTER_ENABLED é obrigatório com IA ativa"
                )
            if (
                self.ai_provider != "openai_compatible"
                or self.ai_response_format not in ("", "json_object")
            ):
                raise ConfiguracaoInvalida("Provedor ou formato de IA inválido")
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
                raise ConfiguracaoInvalida("URL de IA deve pertencer à allowlist HTTPS")
        if effective_env in ("production", "preview"):
            from urllib.parse import urlparse, parse_qs

            problemas = []
            if self.debug:
                problemas.append("DEBUG deve ser false em produção e preview")
            if len(self.jwt_secret) < 32 or self.jwt_secret == "CHANGE-ME":
                problemas.append("JWT_SECRET deve ter pelo menos 32 caracteres")
            if not self.database_url:
                problemas.append("DATABASE_URL é obrigatória em produção e preview")
            if problemas:
                raise ConfiguracaoInvalida("; ".join(problemas))
            # Em Preview e Production, exige TLS com verificação de certificado.
            modos_ssl = parse_qs(
                urlparse(self.database_url).query, keep_blank_values=True
            ).get("sslmode", [])
            if modos_ssl not in (["verify-full"], ["verify-ca"]):
                raise ConfiguracaoInvalida(
                    "DATABASE_URL requer um único sslmode=verify-full ou verify-ca"
                )
            if self.ai_enabled and not self.privacy_filter_enabled:
                raise ConfiguracaoInvalida(
                    "PRIVACY_FILTER_ENABLED é obrigatório com IA ativa"
                )
        return self


# O canal próprio evita registrar o dicionário de configurações ou valores secretos.
logger = logging.getLogger("humanize.inicializacao")
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)
logger.propagate = False


def carregar_settings():
    """Valida a configuração inicial e registra apenas diagnósticos sem valores.

    Returns:
        Configuração validada para o processo atual.

    Raises:
        RuntimeError: Se alguma variável estiver ausente ou inválida.
    """

    try:
        configuracao = Settings()
    except ValidationError as exc:
        # O erro completo do Pydantic pode conter valores de entrada e credenciais.
        for erro in exc.errors(include_url=False):
            causa = erro.get("ctx", {}).get("error")
            if isinstance(causa, ConfiguracaoInvalida):
                logger.error("Configuração inválida: %s", causa)
            else:
                local = erro.get("loc", ())
                campo = (
                    local[0] if local and local[0] in Settings.model_fields else None
                )
                if campo:
                    logger.error("Variável %s possui valor inválido.", campo.upper())
                else:
                    logger.error(
                        "Configuração inválida; revise as variáveis de ambiente."
                    )
        raise RuntimeError(
            "Falha na validação da configuração; consulte os logs."
        ) from None
    except Exception as exc:
        # Não registre str(exc): ela pode conter URLs e outros valores sensíveis.
        logger.error("Falha ao carregar configuração (%s).", type(exc).__name__)
        raise RuntimeError(
            "Falha ao carregar configuração; consulte os logs."
        ) from None

    ambiente = (configuracao.vercel_env or configuracao.app_env).lower()
    logger.info("Configuração validada para o ambiente %s.", ambiente)
    return configuracao


settings = carregar_settings()
