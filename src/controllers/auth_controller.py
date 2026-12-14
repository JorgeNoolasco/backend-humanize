"""Encaminha a autenticação ao serviço."""
from src.services import auth_service


# Encaminha credenciais e IP ao serviço de autenticação.
def autenticar(payload, ip):
    return auth_service.autenticar(payload, ip)
