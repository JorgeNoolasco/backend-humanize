from urllib.parse import quote
from src.config.env import settings
from src.utils.app_error import AppError

def link_whatsapp(mensagem):
    if not settings.whatsapp_number:
        raise AppError("WhatsApp não configurado.", 503, "WHATSAPP_NAO_CONFIGURADO")
    return f"https://wa.me/{settings.whatsapp_number}?text={quote(mensagem)}"
