# Envia a conversa preparada ao provedor compatível com Chat Completions.

import json
import httpx
from src.config.env import settings
from src.utils.app_error import AppError

# Chama o endpoint de IA e aceita um JSON com os campos resposta e triagem.
def consultar_ia(mensagens):
    # Sem as três configurações necessárias, a chamada externa não é executada.
    if not all([settings.ai_api_key, settings.ai_api_url, settings.ai_model]):
        raise AppError("Configure a integração de IA no .env.", 503, "IA_NAO_CONFIGURADA")
    try:
        # A chave vai no cabeçalho; o corpo contém modelo, mensagens e temperatura.
        r = httpx.post(settings.ai_api_url,
            headers={"Authorization": f"Bearer {settings.ai_api_key}"},
            json={"model": settings.ai_model, "messages": mensagens, "temperature": 0.2},
            timeout=30)
        r.raise_for_status()
        # A resposta HTTP segue o formato Chat Completions; o conteúdo deve ser JSON.
        conteudo = r.json()["choices"][0]["message"]["content"]
        dados = json.loads(conteudo)
        # A validação atual verifica presença das chaves, sem validar todo o esquema.
        if not isinstance(dados, dict) or "resposta" not in dados or "triagem" not in dados:
            raise ValueError("Formato inválido")
        return dados
    except (httpx.HTTPError, KeyError, ValueError, IndexError) as exc:
        raise AppError("Falha na integração com IA.", 502, "ERRO_IA") from exc
