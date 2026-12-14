# Aplica limites simples por IP em memória ao chat e às solicitações.

from collections import defaultdict, deque
from time import time
from fastapi import Request
from src.config.env import settings
from src.utils.app_error import AppError
from threading import Lock
import hashlib
import hmac

# Limite em memória: adequado apenas para MVP em uma instância.
# Para produção/múltiplas instâncias, migrar para Redis.
_historico = defaultdict(deque)
_lock = Lock()

# Aplica ao chat a quantidade e a janela configuradas no ambiente.
def limite_chat(request: Request):
    _limitar(request, "chat", settings.chat_rate_limit_requests, settings.chat_rate_limit_window_seconds)


# Aplica um limite separado de dez solicitações por IP a cada hora.
def limitar_solicitacao(request: Request):
    _limitar(request, "solicitacao", settings.solicitacoes_por_ip_hora, 3600)


# Remove registros fora da janela e rejeita novos pedidos quando o limite é atingido.
def _limitar(request, escopo, limite, janela):
    ip = request.client.host if request.client else "desconhecido"
    ip_hash = hmac.new(settings.jwt_secret.encode(), ip.encode(), hashlib.sha256).hexdigest()
    agora = time()
    with _lock:
        fila = _historico[(escopo, ip_hash)]
        while fila and agora - fila[0] > janela:
            fila.popleft()
        if len(fila) >= limite:
            raise AppError("Limite de requisições atingido.", 429, "LIMITE_ATINGIDO")
        fila.append(agora)
