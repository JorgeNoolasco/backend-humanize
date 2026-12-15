"""Expõe a aplicação ASGI usada pelo servidor local e pela Vercel."""

import logging

# Reexporta a aplicação ASGI usada pelo servidor e pela Vercel.
try:
    from src.app import app  # noqa: F401
except ImportError as exc:
    # Não registre a exceção completa: mensagens externas podem conter dados privados.
    logging.getLogger("humanize.inicializacao").error(
        "Falha ao importar a aplicação ou suas dependências (%s).", type(exc).__name__
    )
    raise RuntimeError(
        "Falha ao importar a aplicação; verifique as dependências do deploy."
    ) from None
