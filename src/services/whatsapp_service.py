"""Valida telefones brasileiros e monta links de WhatsApp."""

import re
from urllib.parse import quote

from src.config.env import settings
from src.utils.app_error import AppError

# A lista restringe os DDDs aceitos na normalização de números brasileiros.
_DDDS = frozenset(
    "11 12 13 14 15 16 17 18 19 21 22 24 27 28 31 32 33 34 35 37 38 41 42 43 44 45 46 47 48 49 51 53 54 55 61 62 63 64 65 66 67 68 69 71 73 74 75 77 79 81 82 83 84 85 86 87 88 89 91 92 93 94 95 96 97 98 99".split()
)


def normalizar_telefone(telefone):
    """Valida a estrutura de um telefone brasileiro e acrescenta o país.

    Args:
        telefone: Telefone brasileiro informado para contato.

    Returns:
        Número com DDI 55, ou None quando a estrutura é inválida.
    """

    if not isinstance(telefone, str) or not re.fullmatch(r"[+()0-9 .-]+", telefone):
        return None
    if telefone.count("+") > 1 or (
        "+" in telefone and not telefone.strip().startswith("+")
    ):
        return None
    # Após validar os caracteres, remove a formatação para montar o número.
    numero = re.sub(r"\D", "", telefone)
    # Remove o DDI informado para não acrescentar 55 duas vezes.
    if len(numero) in (12, 13) and numero.startswith("55"):
        numero = numero[2:]
    if len(numero) not in (10, 11) or numero[:2] not in _DDDS:
        return None
    assinante = numero[2:]
    if (len(assinante) == 9 and assinante[0] != "9") or (
        len(assinante) == 8 and assinante[0] not in "2345"
    ):
        return None
    return "55" + numero


def link_cliente(telefone, mensagem=None):
    """Monta o link de WhatsApp do cliente quando o telefone é válido.

    Args:
        telefone: Telefone brasileiro informado para contato.
        mensagem: Texto da mensagem ou mensagem complementar, conforme a operação.

    Returns:
        URL wa.me, ou None quando o telefone é inválido.
    """

    numero = normalizar_telefone(telefone)
    # Números estruturalmente inválidos não geram link de contato.
    if not numero:
        return None
    return (
        "https://wa.me/"
        + numero
        + ("?text=" + quote(mensagem, safe="") if mensagem else "")
    )


def link_whatsapp(mensagem=None):
    """Monta o link opcional para o número configurado da empresa.

    Args:
        mensagem: Texto da mensagem ou mensagem complementar, conforme a operação.

    Returns:
        URL wa.me para o telefone configurado da empresa, quando válido.
    """

    # O link da empresa só é disponibilizado quando a integração está habilitada.
    if not settings.whatsapp_empresa_enabled or not settings.whatsapp_number:
        raise AppError("WhatsApp não configurado.", 503, "WHATSAPP_NAO_CONFIGURADO")
    return link_cliente(settings.whatsapp_number, mensagem)
