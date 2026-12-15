"""Converte exceções em respostas HTTP padronizadas."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.utils.app_error import AppError


def registrar_erros(app):
    """Registra os tratadores globais de exceções na aplicação.

    Args:
        app: Instância FastAPI que receberá os tratadores.
    """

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
        # Não refletir payloads ou dados pessoais da entrada.
        """Oculta o conteúdo de entrada ao responder a erro de validação.

        Args:
            request: Requisição HTTP recebida pela aplicação.
            exc: Exceção capturada pelo tratador.
        """

        return JSONResponse(
            status_code=422,
            content={
                "erro": {
                    "codigo": "VALIDACAO_INVALIDA",
                    "mensagem": "Dados da requisição inválidos.",
                }
            },
        )

    # Falhas inesperadas não expõem detalhes internos na resposta.
    @app.exception_handler(Exception)
    async def erro_interno(request: Request, exc: Exception):
        """Retorna uma mensagem genérica para exceções inesperadas.

        Args:
            request: Requisição HTTP recebida pela aplicação.
            exc: Exceção capturada pelo tratador.
        """

        return JSONResponse(
            status_code=500,
            content={"erro": {"codigo": "ERRO_INTERNO", "mensagem": "Erro interno."}},
        )
