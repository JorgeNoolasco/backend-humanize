"""Expõe a aplicação ASGI usada pelo servidor local e pela Vercel."""

# Reexporta a aplicação ASGI usada pelo servidor e pela Vercel.
from src.app import app  # noqa: F401
