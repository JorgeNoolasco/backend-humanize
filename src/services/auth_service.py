"""Autenticação, política de tentativas e emissão do token de acesso."""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from secrets import token_urlsafe
from src.config.env import settings
from src.repositories.usuarios_repository import buscar_por_email
from src.utils.security import verificar_senha, criar_token, gerar_hash_senha
from src.utils.app_error import AppError

_falhas = defaultdict(deque)
_lock = Lock()
_hash_ficticio = gerar_hash_senha(token_urlsafe(48))


# Verifica limite de tentativas, senha e situação do usuário antes de emitir JWT.
def autenticar(payload, ip):
    email = str(payload.email).lower()
    chave = (ip, email)
    agora = monotonic()
    janela = settings.login_janela_minutos * 60
    with _lock:
        fila = _falhas[chave]
        while fila and agora - fila[0] >= janela:
            fila.popleft()
        if len(fila) >= settings.login_max_tentativas:
            raise AppError("Limite de tentativas atingido.", 429, "LIMITE_ATINGIDO")
    usuario = buscar_por_email(email)
    senha_valida = verificar_senha(payload.senha, usuario["senha_hash"] if usuario else _hash_ficticio)
    if not usuario or not senha_valida or not usuario["ativo"]:
        with _lock:
            _falhas[chave].append(agora)
        raise AppError("E-mail ou senha inválidos.", 401, "NAO_AUTENTICADO")
    with _lock:
        _falhas.pop(chave, None)
    token = criar_token({"sub": str(usuario["id"])})
    return {"usuario": {k: usuario[k] for k in ("id", "nome", "perfil")}, "access_token": token,
            "token_type": "bearer", "expires_in": settings.jwt_expiration_minutes * 60}
