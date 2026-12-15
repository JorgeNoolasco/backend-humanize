"""Smoke test opt-in; pode consumir créditos. Nunca roda na suíte comum."""

import os

import pytest


@pytest.mark.skipif(
    os.getenv("RUN_GROQ_LIVE_TESTS") != "1", reason="Groq real não solicitada"
)
def test_groq_real_json():
    from urllib.parse import urlparse
    from src.config.env import settings
    from src.services.ia_service import consultar_ia, Resposta
    from src.services.prompt_service import montar_prompt
    from src.services.response_guard_service import validar_resposta

    assert settings.ai_enabled and settings.ai_api_key
    assert (
        urlparse(settings.ai_api_url or settings.ai_api_base_url).hostname
        == "api.groq.com"
    )
    contexto = {"produtos": [], "sem_resultados": True, "modo": "busca"}
    mensagens = montar_prompt(
        "Preciso de uma caixa para minha obra.", contexto_catalogo=contexto
    )
    resultado = consultar_ia(mensagens, validar=lambda r: validar_resposta(r, contexto))
    Resposta.model_validate(resultado)
    assert not resultado["triagem"]["produto_slugs"]
