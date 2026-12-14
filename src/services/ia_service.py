# Envia a conversa preparada ao provedor compatível com Chat Completions.

import httpx
from threading import BoundedSemaphore
from src.config.env import settings

_limite = BoundedSemaphore(settings.ai_max_concorrentes)

# Envia a requisição HTTP com a chave no cabeçalho e extrai o conteúdo da primeira resposta.
def consultar_ia(mensagens):
    if not all((settings.ai_api_key, settings.ai_api_url, settings.ai_model)):
        raise ValueError("Provedor de IA não configurado")
    corpo = {"model":settings.ai_model,"messages":mensagens,"temperature":settings.ai_temperature,"max_tokens":settings.ai_max_tokens}
    if settings.ai_json_mode:
        corpo['response_format'] = {'type': 'json_object'}
    with _limite:
        response = httpx.post(settings.ai_api_url, headers={"Authorization":f"Bearer {settings.ai_api_key}"},
                              json=corpo, timeout=settings.ai_timeout_seconds)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
