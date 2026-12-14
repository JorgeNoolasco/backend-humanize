from collections import defaultdict, deque
from time import time
from fastapi import Request
from src.config.env import settings
from src.utils.app_error import AppError

# Limite em memória: adequado apenas para MVP em uma instância.
# Para produção/múltiplas instâncias, migrar para Redis.
_historico = defaultdict(deque)

def limite_chat(request: Request):
    ip = request.client.host if request.client else "desconhecido"
    agora = time()
    fila = _historico[ip]
    while fila and agora - fila[0] > settings.chat_rate_limit_window_seconds:
        fila.popleft()
    if len(fila) >= settings.chat_rate_limit_requests:
        raise AppError("Limite de mensagens atingido.", 429, "LIMITE_CHAT")
    fila.append(agora)
