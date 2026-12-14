# Converte exceções em respostas JSON no formato adotado pela API.

import logging
from uuid import uuid4
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from src.utils.app_error import AppError

logger = logging.getLogger(__name__)


# Monta o objeto de erro com código, mensagem e, quando fornecidos, campos inválidos.
def resposta(status, codigo, mensagem, campos=None):
    erro = {"codigo": codigo, "mensagem": mensagem}
    if campos:
        erro["campos"] = campos
    return JSONResponse(status_code=status, content={"erro": erro})


# Registra os conversores globais de exceções para respostas HTTP padronizadas.
def registrar_erros(app):
    # Preserva o status, o código e a mensagem de erros esperados da aplicação.
    @app.exception_handler(AppError)
    async def app_error(request, exc):
        return resposta(exc.status, exc.codigo, exc.mensagem)

    # Transforma erros de entrada em HTTP 400 sem repetir os valores enviados.
    @app.exception_handler(RequestValidationError)
    async def validacao(request, exc):
        campos = {".".join(str(x) for x in item["loc"] if x not in ("body", "query", "path")): "Valor ausente ou inválido." for item in exc.errors()}
        return resposta(400, "VALIDACAO", "Dados inválidos.", campos)

    # Traduz exceções HTTP do framework para os códigos adotados pela API.
    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        codigo = {401: "NAO_AUTENTICADO", 403: "SEM_PERMISSAO", 404: "NAO_ENCONTRADO", 405: "METODO_NAO_PERMITIDO", 409: "ESTADO_INVALIDO", 410: "SESSAO_EXPIRADA", 429: "LIMITE_ATINGIDO"}.get(exc.status_code, "VALIDACAO")
        return resposta(exc.status_code, codigo, "Requisição não pôde ser atendida.")

    # Registra apenas metadados e retorna uma mensagem genérica para falhas inesperadas.
    @app.exception_handler(Exception)
    async def erro_interno(request, exc):
        logger.error("Erro interno request_id=%s tipo=%s", uuid4(), type(exc).__name__)
        return resposta(500, "ERRO_INTERNO", "Erro interno.")
