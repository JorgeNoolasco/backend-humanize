# Monta um link de WhatsApp usando o número configurado da empresa.

from urllib.parse import quote
from src.config.env import settings
from src.utils.app_error import AppError

# Codifica a mensagem e monta o link com o número da empresa definido nas configurações.
def link_whatsapp(mensagem):
    if not settings.whatsapp_number:
        raise AppError("WhatsApp não configurado.", 503, "WHATSAPP_NAO_CONFIGURADO")
    return f"https://wa.me/{settings.whatsapp_number}?text={quote(mensagem)}"
