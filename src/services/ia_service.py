"""Valida e consulta um provedor de IA compatível com Chat Completions."""

# Bibliotecas padrão apoiam o timeout, a leitura de JSON e a validação de destino.
import asyncio
import ipaddress
import json
import socket
from urllib.parse import urlparse
import httpx
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
from src.config.env import settings
from src.utils.app_error import AppError


# Os campos estruturados são validados antes de serem persistidos ou devolvidos.
class Triagem(BaseModel):
    """Representa os dados técnicos estruturados retornados pelo provedor."""

    model_config = ConfigDict(extra="ignore")
    resumo: str | None = Field(default=None, max_length=2000)
    necessidade: str | None = Field(default=None, max_length=1000)
    aplicacao: str | None = Field(default=None, max_length=150)
    produto_interesse: str | None = Field(default=None, max_length=150)
    produto_slug: str | None = Field(default=None, max_length=150)
    produto_slugs: list[str] = Field(default_factory=list, max_length=20)
    medidas_informadas: str | None = Field(default=None, max_length=500)
    local: str | None = Field(default=None, max_length=500)
    circulacao: Literal["pedestres", "veiculos", "outras", "desconhecida"] | None = None
    sob_medida: bool | None = None
    informacoes_pendentes: list[str] = Field(default_factory=list, max_length=20)
    encaminhar_funcionario: bool = False


class Resposta(BaseModel):
    """Representa a resposta conversacional e sua triagem estruturada."""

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


def consultar_ia(mensagens):
    """Consulta o provedor com tentativas limitadas e valida a resposta estruturada.

    Args:
        mensagens: Lista de mensagens técnicas enviadas ao provedor.

    Returns:
        Dicionário validado contendo resposta e triagem.
    """

    if not settings.ai_enabled:
        raise AppError(
            "IA indisponível. Solicite atendimento humano.", 503, "IA_INDISPONIVEL"
        )
    if settings.ai_provider != "openai_compatible":
        raise AppError("IA indisponível.", 503, "IA_INDISPONIVEL")
    url = _url()
    # A chave de API segue no cabeçalho, não no corpo nem na resposta do cliente.
    body = {
        "model": settings.ai_model,
        "messages": mensagens,
        "temperature": settings.ai_temperature,
        "max_tokens": settings.ai_max_tokens,
    }
    # O formato estruturado é enviado apenas quando configurado.
    if settings.ai_response_format:
        body["response_format"] = {"type": settings.ai_response_format}

    async def tentar():
        """Executa as tentativas HTTP e valida o JSON retornado pelo provedor."""

        # As tentativas são limitadas e não expõem o corpo bruto em caso de erro.
        for _ in range(settings.ai_max_retries + 1):
            try:
                r = await _post(
                    url,
                    {"Authorization": "Bearer " + settings.ai_api_key},
                    body,
                    settings.ai_timeout_seconds,
                )
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"].strip()
                # Remove cercas Markdown antes de validar o JSON do provedor.
                if content.startswith("```"):
                    content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
                return Resposta.model_validate(json.loads(content)).model_dump()
            except (
                httpx.HTTPError,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                AttributeError,
            ):
                pass
        raise AppError(
            "IA indisponível. Solicite atendimento humano.", 503, "IA_INDISPONIVEL"
        )

    try:
        # O prazo total envolve todas as tentativas assíncronas da requisição.
        return asyncio.run(
            asyncio.wait_for(
                tentar(),
                timeout=settings.ai_timeout_seconds * (settings.ai_max_retries + 1),
            )
        )
    except TimeoutError:
        raise AppError(
            "IA indisponível. Solicite atendimento humano.", 503, "IA_INDISPONIVEL"
        )
