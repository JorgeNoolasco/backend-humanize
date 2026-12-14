# Aplica limites simples por IP em memória ao chat e às solicitações.

from collections import defaultdict, deque
from time import time
from fastapi import Request
from src.config.env import settings
from src.utils.app_error import AppError

# Limite em memória: adequado apenas para MVP em uma instância.
# Para produção/múltiplas instâncias, migrar para Redis.
_historico = defaultdict(deque)

# Conta requisições recentes por IP em memória e rejeita aquelas que ultrapassam o limite configurado.
def limite_chat(request: Request):
    # A chave é o IP observado diretamente pela aplicação, sem ler cabeçalhos de proxy.
    ip = request.client.host if request.client else "desconhecido"
    agora = time()
    fila = _historico[ip]
    # Retira do início da fila os registros que já saíram da janela de tempo.
    while fila and agora - fila[0] > settings.chat_limit_window_seconds:
        fila.popleft()
    if len(fila) >= settings.chat_limit_requests:
        raise AppError("Limite de mensagens atingido.", 429, "LIMITE_CHAT")
    # Registra a tentativa aceita para contá-la nas próximas chamadas.
    fila.append(agora)
