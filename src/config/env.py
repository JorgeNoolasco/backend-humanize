"""Lê e valida as configurações do ambiente de execução."""

import logging

# O Pydantic lê variáveis de ambiente e valida a configuração antes do uso.
from pydantic import ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfiguracaoInvalida(ValueError):
    """Identifica mensagens de validação fixas e seguras para os logs."""


def adaptar_url_neon(url: str) -> str:
    """Adapta a URI padrao do Neon para TLS com verificacao de identidade.

    Preserva credenciais codificadas e parametros nao relacionados ao TLS.
    Nao aceita parametros duplicados nem destinos alternativos via query.
    URLs de outros provedores permanecem sujeitas a validacao existente.
    """
    from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

    url = url.strip()
    if not url:
        return url
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if not host.lower().endswith(".neon.tech"):
            return url
        if parsed.scheme not in ("postgresql", "postgres") or parsed.fragment:
            raise ConfiguracaoInvalida("URI do Neon invalida")
        pares = parse_qsl(parsed.query, keep_blank_values=True)
        # Impede que parametros de conexao na query substituam o servidor da URI.
        if any(k in ("host", "hostaddr", "service", "servicefile") for k, _ in pares):
            raise ConfiguracaoInvalida("URI do Neon contem destino alternativo")
        modos = [v for k, v in pares if k == "sslmode"]
        certificados = [v for k, v in pares if k == "sslrootcert"]
        if modos not in (["require"], ["verify-full"]):
            raise ConfiguracaoInvalida(
                "URI do Neon requer um unico sslmode=require ou verify-full"
            )
        if len(certificados) > 1 or certificados == [""]:
            raise ConfiguracaoInvalida("URI do Neon possui sslrootcert invalido")
        pares = [(k, "verify-full" if k == "sslmode" else v) for k, v in pares]
        if not certificados:
            pares.append(("sslrootcert", "system"))
        return urlunsplit(parsed._replace(query=urlencode(pares)))
    except ConfiguracaoInvalida:
        raise
    except ValueError:
        raise ConfiguracaoInvalida("URI de banco invalida") from None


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