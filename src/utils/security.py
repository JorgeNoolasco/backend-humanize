import jwt
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
from src.config.env import settings
from src.utils.app_error import AppError

_hash = PasswordHash.recommended()

def gerar_hash_senha(senha): return _hash.hash(senha)
def verificar_senha(senha, senha_hash): return _hash.verify(senha, senha_hash)

def criar_token(payload):
    dados = payload.copy()
    dados["iat"] = datetime.now(timezone.utc)
    dados["exp"] = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiration_minutes)
    return jwt.encode(dados, settings.jwt_secret, algorithm=settings.jwt_algorithm)

def decodificar_token(token):
    try: return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc: raise AppError("Token inválido ou expirado.",401,"NAO_AUTENTICADO") from exc
