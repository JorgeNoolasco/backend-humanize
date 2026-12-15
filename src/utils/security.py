"""Fornece hash de senhas e emissão e validação de JWT."""

# Concentra o hash de senhas e a emissão e validação de tokens JWT.

import jwt
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
from src.config.env import settings
from src.utils.app_error import AppError

# A biblioteca escolhe os parâmetros recomendados para gerar e verificar hashes.
# O pwdlib escolhe os parâmetros recomendados para o hash de senha.
_hash = PasswordHash.recommended()


# Gera um hash de senha com o algoritmo recomendado pela biblioteca pwdlib.
def gerar_hash_senha(senha):
    """Gera um hash de senha usando os parâmetros recomendados pelo pwdlib.

    Args:
        senha: Senha em texto recebida para gerar ou verificar o hash.

    Returns:
        Hash de senha gerado pelo algoritmo configurado no pwdlib.
    """

    return _hash.hash(senha)


# Compara a senha informada com o hash armazenado, sem recuperar a senha original.
def verificar_senha(senha, senha_hash):
    """Compara uma senha informada com o hash armazenado.

    Args:
        senha: Senha em texto recebida para gerar ou verificar o hash.
        senha_hash: Hash previamente armazenado para comparação.

    Returns:
        True quando a senha corresponde ao hash informado.
    """

    return _hash.verify(senha, senha_hash)


# Acrescenta emissão e expiração ao payload e assina o JWT.
def criar_token(payload):
    # Copiar evita modificar o dicionário recebido pelo chamador.
    """Assina um JWT com expiração usando a configuração da aplicação.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.

    Returns:
        JWT assinado e com prazo de expiração.
    """

    if len(settings.jwt_secret) < 32 or settings.jwt_secret == "CHANGE-ME":
        raise AppError("Autenticação não configurada.", 503, "AUTH_NAO_CONFIGURADA")
    # Copia o payload antes de acrescentar o prazo de expiração do JWT.
    dados = payload.copy()
    # exp limita a validade do token, usando o relógio UTC.
    dados["exp"] = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_expiration_minutes
    )
    return jwt.encode(dados, settings.jwt_secret, algorithm=settings.jwt_algorithm)


# Verifica assinatura e validade do JWT e traduz falhas em erro de autenticação.
def decodificar_token(token):
    # O decode aceita somente o algoritmo declarado na configuração da aplicação.
    """Confere a assinatura e a validade de um JWT recebido.

    Args:
        token: Credencial secreta associada à sessão.

    Returns:
        Payload do JWT após validar assinatura e prazo.
    """

    if len(settings.jwt_secret) < 32 or settings.jwt_secret == "CHANGE-ME":
        raise AppError("Autenticação não configurada.", 503, "AUTH_NAO_CONFIGURADA")
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise AppError("Token inválido ou expirado.", 401, "TOKEN_INVALIDO") from exc
