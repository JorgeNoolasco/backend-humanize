# Concentra o hash de senhas e a emissão e validação de tokens JWT.

import jwt
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
from src.config.env import settings
from src.utils.app_error import AppError

# A biblioteca escolhe os parâmetros recomendados para gerar e verificar hashes.
_hash = PasswordHash.recommended()

# Gera um hash de senha com o algoritmo recomendado pela biblioteca pwdlib.
def gerar_hash_senha(senha): return _hash.hash(senha)
# Compara a senha informada com o hash armazenado, sem recuperar a senha original.
def verificar_senha(senha, senha_hash): return _hash.verify(senha, senha_hash)

# Acrescenta emissão e expiração ao payload e assina o JWT.
def criar_token(payload):
    # Copiar evita modificar o dicionário recebido pelo chamador.
    dados = payload.copy()
    # exp limita a validade do token, usando o relógio UTC.
    dados["exp"] = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiration_minutes)
    return jwt.encode(dados, settings.jwt_secret, algorithm=settings.jwt_algorithm)

# Verifica assinatura e validade do JWT e traduz falhas em erro de autenticação.
def decodificar_token(token):
    # O decode aceita somente o algoritmo declarado na configuração da aplicação.
    try: return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc: raise AppError("Token inválido ou expirado.",401,"TOKEN_INVALIDO") from exc
