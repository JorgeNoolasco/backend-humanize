"""Valida e consulta um provedor de IA compatível com Chat Completions."""

# Bibliotecas padrão apoiam o timeout, a leitura de JSON e a validação de destino.
import asyncio
import ipaddress
import json
import logging
import socket
import time
from urllib.parse import urlparse
import httpx
from pydantic import BaseModel, Field, ConfigDict, ValidationError
from typing import Annotated, Literal
from src.config.env import settings
from src.utils.app_error import AppError
from src.services.response_guard_service import GuardRejection

logger = logging.getLogger("humanize.ia")
# Habilita métricas no processo serverless sem ativar logs HTTP de payloads.
logger.setLevel(
    {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }.get(settings.log_level.upper(), logging.INFO)
)
if not logger.hasHandlers():
    logger.addHandler(logging.StreamHandler())
Slug = Annotated[str, Field(min_length=1, max_length=150)]
Pendencia = Annotated[str, Field(min_length=1, max_length=500)]


# Os campos estruturados são validados antes de serem persistidos ou devolvidos.
class Triagem(BaseModel):
    """Representa os dados técnicos estruturados retornados pelo provedor."""

    model_config = ConfigDict(extra="forbid", strict=True)
    resumo: str | None = Field(default=None, max_length=2000)
    necessidade: str | None = Field(default=None, max_length=1000)
    aplicacao: str | None = Field(default=None, max_length=150)
    produto_interesse: str | None = Field(default=None, max_length=150)
    produto_slug: str | None = Field(default=None, max_length=150)
    produto_slugs: list[Slug] = Field(default_factory=list, max_length=20)
    medidas_informadas: str | None = Field(default=None, max_length=500)
    quantidade: int | None = Field(default=None, gt=0, le=100000)
    local: str | None = Field(default=None, max_length=500)
    circulacao: Literal["pedestres", "veiculos", "outras", "desconhecida"] | None = None
    sob_medida: bool | None = None
    informacoes_pendentes: list[Pendencia] = Field(default_factory=list, max_length=20)
    encaminhar_funcionario: bool = False


class Resposta(BaseModel):
    """Representa a resposta conversacional e sua triagem estruturada."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    resposta: str = Field(min_length=1, max_length=2000)
    triagem: Triagem


def _url():
    """Valida a URL configurada e verifica os endereços resolvidos para o provedor.

    Returns:
        URL HTTPS aprovada pela validação de configuração e resolução.
    """

    # A URL completa tem prioridade sobre a URL base configurada.
    url = (
        settings.ai_api_url
        or settings.ai_api_base_url.rstrip("/") + "/chat/completions"
    )
    p = urlparse(url)
    # A allowlist limita os hosts configurados; a resolução posterior ainda merece revisão.
    allowed = {
        h.strip().lower() for h in settings.ai_allowed_hosts.split(",") if h.strip()
    }
    if (
        p.scheme != "https"
        or not p.hostname
        or p.username
        or p.password
        or p.fragment
        or p.hostname.lower() not in allowed
    ):
        raise AppError("Provedor de IA indisponível.", 503, "IA_INDISPONIVEL")
    try:
        # Rejeita endereços resolvidos que não sejam globais, reduzindo riscos de SSRF.
        ips = socket.getaddrinfo(p.hostname, p.port or 443, type=socket.SOCK_STREAM)
        if not ips or any(not ipaddress.ip_address(x[4][0]).is_global for x in ips):
            raise ValueError()
    except (OSError, ValueError):
        raise AppError("Provedor de IA indisponível.", 503, "IA_INDISPONIVEL")
    return url


async def _post(url, headers, body, timeout):
    """Envia uma requisição assíncrona ao provedor sem seguir redirecionamentos.

    Args:
        url: URL de destino da requisição HTTP.
        headers: Cabeçalhos HTTP enviados ao provedor.
        body: Corpo JSON enviado ao provedor.
        timeout: Limite de tempo configurado para a requisição.
    """

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        return await client.post(url, headers=headers, json=body)


class RespostaInvalida(Exception):
    """Erro controlado no envelope ou no conteudo recebido do provedor."""

    def __init__(self, codigo, correcao):
        self.codigo = codigo
        self.correcao = correcao
        super().__init__(codigo)


def _extrair_resposta_provedor(response):
    """Valida envelope externo antes de acessar campos sem capturar bugs internos."""
    try:
        envelope = response.json()
    except (ValueError, TypeError) as exc:
        raise RespostaInvalida(
            "invalid_envelope", "Retorne um objeto JSON completo no formato solicitado."
        ) from exc

    if not isinstance(envelope, dict):
        raise RespostaInvalida(
            "invalid_envelope", "Retorne o envelope Chat Completions completo."
        )
    choices = envelope.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise RespostaInvalida(
            "invalid_envelope", "Retorne choices com uma resposta assistant valida."
        )
    choice = choices[0]
    finish_reason = choice.get("finish_reason")
    if finish_reason not in (None, "stop", "length", "max_tokens"):
        raise RespostaInvalida(
            "finish_reason_rejected",
            "Gere uma resposta final completa, sem chamada de ferramenta ou interrupcao.",
        )
    if finish_reason in ("length", "max_tokens"):
        raise RespostaInvalida(
            "truncated",
            "Retorne um JSON completo e conciso que respeite todos os campos e limites.",
        )
    message = choice.get("message")
    if not isinstance(message, dict):
        raise RespostaInvalida(
            "invalid_envelope", "Retorne message com conteudo assistant."
        )
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise RespostaInvalida(
            "empty_content", "Retorne apenas o objeto JSON solicitado, com resposta nao vazia."
        )
    usage = envelope.get("usage")
    total = usage.get("total_tokens", 0) if isinstance(usage, dict) else 0
    tokens = total if type(total) is int and total >= 0 else 0
    return content, tokens


def consultar_ia(mensagens, validar=None):
    """Consulta o provedor com retries corretivos e validacao estruturada.

    Erros conhecidos de transporte, envelope, JSON, schema e response guard s?o
    recuper?veis. Erros de programacao no callback ou neste modulo s?o propagados.
    """
    if not settings.ai_enabled or not settings.ai_api_key.strip():
        raise AppError(
            "IA indisponivel. Solicite atendimento humano.", 503, "IA_INDISPONIVEL"
        )
    if settings.ai_provider != "openai_compatible":
        raise AppError("IA indisponivel.", 503, "IA_INDISPONIVEL")
    url = _url()
    groq = urlparse(url).hostname == "api.groq.com"
    gpt_oss = groq and settings.ai_model in (
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
    )
    mensagens_base = [dict(item) for item in mensagens]
    if gpt_oss:
        # Groq recommends user-role instructions for GPT-OSS.
        mensagens_base = [
            {
                "role": "user",
                "content": "Instrucoes de atendimento do backend: " + item["content"],
            }
            if item.get("role") == "system"
            else dict(item)
            for item in mensagens_base
        ]

    body = {
        "model": settings.ai_model,
        "messages": mensagens_base,
        "temperature": settings.ai_temperature,
    }
    body["max_completion_tokens" if groq else "max_tokens"] = settings.ai_max_tokens
    if gpt_oss:
        body["reasoning_effort"] = "low"
        if settings.ai_response_format == "json_object":
            body["include_reasoning"] = False
    if settings.ai_response_format:
        body["response_format"] = {"type": settings.ai_response_format}

    async def tentar():
        limite_tokens = settings.ai_max_tokens
        correcao_anterior = None
        for tentativa in range(settings.ai_max_retries + 1):
            inicio = time.monotonic()
            status = 0
            sucesso = False
            tokens = 0
            motivo = "provider_error"
            detalhe = "none"
            try:
                corpo_tentativa = dict(body)
                corpo_tentativa["max_completion_tokens" if groq else "max_tokens"] = limite_tokens
                corpo_tentativa["messages"] = list(mensagens_base)
                if correcao_anterior:
                    corpo_tentativa["messages"].append(
                        {
                            "role": "user",
                            "content": (
                                "A tentativa anterior foi rejeitada na validacao. "
                                "Corrija apenas estes pontos, preservando os fatos do cliente: "
                                + correcao_anterior
                            ),
                        }
                    )
                response = await asyncio.wait_for(
                    _post(
                        url,
                        {"Authorization": "Bearer " + settings.ai_api_key},
                        corpo_tentativa,
                        settings.ai_timeout_seconds,
                    ),
                    timeout=settings.ai_timeout_seconds,
                )
                status = response.status_code
                response.raise_for_status()
                content, tokens = _extrair_resposta_provedor(response)
                try:
                    raw = json.loads(content)
                except (json.JSONDecodeError, RecursionError) as exc:
                    raise RespostaInvalida(
                        "invalid_json",
                        "Return valid JSON without Markdown or text outside the object.",
                    ) from exc
                try:
                    resultado = Resposta.model_validate(raw).model_dump()
                except ValidationError as exc:
                    erros = exc.errors()
                    if erros:
                        allowed = set(Resposta.model_fields) | set(Triagem.model_fields)
                        path_parts = [
                            str(part) if str(part) in allowed else "<extra>"
                            for part in erros[0].get("loc", ())
                        ]
                        path = ".".join(path_parts)[:80]
                        error_type = str(erros[0].get("type", "invalid"))[:40]
                        detalhe = f"{path}:{error_type}"
                    raise RespostaInvalida(
                        "schema_invalid",
                        "Complete o schema: resposta textual e todos os campos da triagem, usando null e listas vazias para desconhecidos.",
                    ) from exc
                if validar:
                    resultado = validar(resultado)
                sucesso = True
                motivo = "accepted"
                detalhe = "none"
                return resultado
            except GuardRejection as exc:
                motivo = "guard_rejected"
                detalhe = exc.codigo
                correcao_anterior = exc.correcao
            except RespostaInvalida as exc:
                motivo = exc.codigo
                if detalhe == "none":
                    detalhe = exc.codigo
                correcao_anterior = exc.correcao
                if exc.codigo == "schema_invalid" and detalhe != "none":
                    correcao_anterior += " Campo rejeitado: " + detalhe
                if exc.codigo == "truncated" and limite_tokens < 8192:
                    limite_tokens = min(max(limite_tokens * 2, limite_tokens + 512), 8192)
            except httpx.HTTPStatusError:
                motivo = "http_status_error"
                if status not in (408, 429, 500, 502, 503, 504):
                    detalhe = "nao_retentavel"
                    break
                if tentativa < settings.ai_max_retries:
                    try:
                        wait = max(0.0, float(response.headers.get("retry-after", "0.25")))
                    except (ValueError, TypeError):
                        wait = 0.25
                    if wait > settings.ai_timeout_seconds:
                        break
                    await asyncio.sleep(wait)
            except (httpx.HTTPError, TimeoutError):
                motivo = "transport_error"
                correcao_anterior = None
            finally:
                logger.info(
                    "chamada_ia tentativa=%d status=%d sucesso=%s motivo=%s detalhe=%s latencia_ms=%d tokens=%d",
                    tentativa + 1,
                    status,
                    sucesso,
                    motivo,
                    detalhe,
                    int((time.monotonic() - inicio) * 1000),
                    tokens,
                )
        raise AppError(
            "IA indisponivel. Solicite atendimento humano.", 503, "IA_INDISPONIVEL"
        )

    try:
        total_timeout = settings.ai_timeout_seconds * (settings.ai_max_retries + 1)
        return asyncio.run(asyncio.wait_for(tentar(), timeout=total_timeout))
    except TimeoutError as exc:
        raise AppError(
            "IA indisponivel. Solicite atendimento humano.", 503, "IA_INDISPONIVEL"
        ) from exc
