import httpx
from src.config.env import settings


def consultar_ia(mensagens):
    if not all((settings.ai_api_key, settings.ai_api_url, settings.ai_model)):
        raise ValueError("Provedor de IA não configurado")
    response = httpx.post(settings.ai_api_url, headers={"Authorization":f"Bearer {settings.ai_api_key}"},
                          json={"model":settings.ai_model,"messages":mensagens,"temperature":settings.ai_temperature,"max_tokens":settings.ai_max_tokens}, timeout=settings.ai_timeout_seconds)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
