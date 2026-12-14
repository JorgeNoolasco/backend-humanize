"""Encaminha a autenticação ao serviço."""
from src.services import auth_service


def autenticar(payload, ip):
    return auth_service.autenticar(payload, ip)
