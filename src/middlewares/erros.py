from fastapi import Request
from fastapi.responses import JSONResponse
from src.utils.app_error import AppError

def registrar_erros(app):
    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content={"erro": {"codigo": exc.codigo, "mensagem": exc.mensagem}})

    @app.exception_handler(Exception)
    async def erro_interno(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"erro": {"codigo": "ERRO_INTERNO", "mensagem": "Erro interno."}})
