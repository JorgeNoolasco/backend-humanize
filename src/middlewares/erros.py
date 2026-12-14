# Converte exceções em respostas JSON no formato adotado pela API.

from fastapi import Request
from fastapi.responses import JSONResponse
from src.utils.app_error import AppError

# Registra os tratadores das exceções esperadas e das falhas inesperadas.
def registrar_erros(app):
    # Transforma AppError em JSON com o status, código e mensagem fornecidos.
    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content={"erro": {"codigo": exc.codigo, "mensagem": exc.mensagem}})

    # Responde HTTP 500 com mensagem genérica quando ocorre outra exceção.
    @app.exception_handler(Exception)
    async def erro_interno(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"erro": {"codigo": "ERRO_INTERNO", "mensagem": "Erro interno."}})
