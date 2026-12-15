"""Converte exceções em respostas HTTP padronizadas."""

import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError, InterfaceError

from src.utils.app_error import AppError


def erro_interno(exc):
    """Registra o tipo da falha e responde sem detalhes internos."""

    logging.getLogger(__name__).error("Falha inesperada: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"erro": {"codigo": "ERRO_INTERNO", "mensagem": "Erro interno."}},
    )


def registrar_erros(app):
    """Registra os tratadores globais de exceções na aplicação.

    Args:
        app: Instância FastAPI que receberá os tratadores.
    """

    @app.exception_handler(OperationalError)
    @app.exception_handler(InterfaceError)
    async def banco_indisponivel(request: Request, exc: Exception):
        """Oculta credenciais/SQL e permite nova tentativa após falha transitória."""
        return JSONResponse(
            status_code=503,
            content={
                "erro": {
                    "codigo": "BANCO_INDISPONIVEL",
                    "mensagem": "Atendimento temporariamente indisponível. Tente novamente.",
                }
            },
        )

    # Erros esperados preservam apenas a mensagem e o código públicos.
    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        """Converte um erro esperado em resposta JSON padronizada.

        Args:
            request: Requisição HTTP recebida pela aplicação.
            exc: Exceção capturada pelo tratador.
        """

        return JSONResponse(
            status_code=exc.status,
            content={"erro": {"codigo": exc.codigo, "mensagem": exc.mensagem}},
        )

    # Erros de entrada não refletem os valores recebidos na requisição.
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        """Devolve apenas o primeiro nome de campo de cada localização inválida."""

        locais = (erro["loc"] for erro in exc.errors())
        campos = list(
            dict.fromkeys(
                local[1]
                for local in locais
                if len(local) > 1 and isinstance(local[1], str)
            )
        )
        return JSONResponse(
            status_code=422,
            content={
                "erro": {
                    "codigo": "VALIDACAO_INVALIDA",
                    "mensagem": "Dados da requisição inválidos.",
                    "campos": campos,
                }
            },
        )
