import re
from urllib.parse import quote
from src.config.env import settings
from src.utils.app_error import AppError


def montar_link(telefone, nome, tipo):
    if not re.fullmatch(r"[0-9]{10,11}", telefone):
        raise AppError("Telefone inválido.",400,"VALIDACAO")
    primeiro = nome.strip().split()[0]
    texto = f"Olá, {primeiro}! Recebemos sua solicitação sobre {tipo}. Como podemos ajudar?"
    return f"https://wa.me/{settings.whatsapp_default_country_code}{telefone}?text={quote(texto, safe='')}"
