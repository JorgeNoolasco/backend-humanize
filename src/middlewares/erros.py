"""Converts exceptions into safe, consistent HTTP responses."""

import logging
import re
import traceback

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import Error as PsycopgError
from psycopg import InterfaceError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.utils.app_error import AppError


def resposta_http(exc):
    """Preserves the HTTP status without reflecting arbitrary exception details."""

    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={
            "erro": {
                "codigo": f"HTTP_{exc.status_code}",
                "mensagem": "A requisi\u00e7\u00e3o n\u00e3o p\u00f4de ser conclu\u00edda.",
            }
        },
    )


def _sanitizar_texto_diagnostico(valor):
    """Keeps known PostgreSQL error templates and redacts arbitrary values."""

    if not isinstance(valor, str) or not valor:
        return "indisponivel"
    texto = " ".join(
        ch if ch.isprintable() else " " for ch in valor[:2000].split()
    )
    patterns = (
        (r"(?i)^column .+ does not exist$", "column does not exist"),
        (r"(?i)^relation .+ does not exist$", "relation does not exist"),
        (
            r"(?i)^duplicate key value violates unique constraint .+$",
            "duplicate key violates unique constraint",
        ),
        (r"(?i)^null value in column .+ violates not-null constraint$", "not-null constraint violation"),
        (r"(?i)^value too long for type .+$", "value too long for database type"),
    )
    for pattern, safe in patterns:
        if re.fullmatch(pattern, texto):
            return safe
    tipo = re.fullmatch(
        r"(?i)invalid input syntax for type ([a-z0-9_ ]+):.*", texto
    )
    if tipo:
        return f"invalid input syntax for type {tipo.group(1).strip().lower()}"
    if re.search(r"(?i)violates .+ constraint", texto):
        return "database constraint violation"
    return "database error (message redacted)"


def _local_codigo(exc):
    """Returns a relative source location, never the machine's absolute path."""

    frames = traceback.extract_tb(exc.__traceback__) if exc.__traceback__ else []
    for frame in reversed(frames):
        caminho = frame.filename.replace("\\", "/")
        if "/src/" in caminho:
            relativo = "src/" + caminho.rsplit("/src/", 1)[1]
            if relativo != "src/middlewares/erros.py":
                return f"{relativo}:{frame.lineno}:{frame.name}"
    return "indisponivel"


def registrar_erro_postgres(exc, request=None):
    """Logs safe PostgreSQL diagnostics without SQL text or bound parameters."""

    diag = getattr(exc, "diag", None)

    def identificador(nome):
        valor = getattr(diag, nome, None) if diag is not None else None
        if not isinstance(valor, str) or not valor:
            return "indisponivel"
        return re.sub(r"[^A-Za-z0-9_$.-]", "?", valor[:128])

    primary = getattr(diag, "message_primary", None) if diag is not None else None
    request_id = getattr(getattr(request, "state", None), "request_id", "indisponivel")
    route = getattr(request.scope.get("route"), "path", "indisponivel") if request else "indisponivel"
    logging.getLogger(__name__).error(
        "PostgreSQL exception type=%s sqlstate=%s column=%s table=%s primary=%s location=%s request_id=%s route=%s",
        type(exc).__name__,
        getattr(exc, "sqlstate", None) or "indisponivel",
        identificador("column_name"),
        identificador("table_name"),
        _sanitizar_texto_diagnostico(primary),
        _local_codigo(exc),
        request_id,
        route,
    )


def erro_interno(exc, request=None):
    """Returns a generic internal error while recording safe PostgreSQL details."""

    if isinstance(exc, StarletteHTTPException):
        return resposta_http(exc)
    if isinstance(exc, PsycopgError):
        registrar_erro_postgres(exc, request)
    else:
        request_id = getattr(getattr(request, "state", None), "request_id", "indisponivel")
        route = getattr(request.scope.get("route"), "path", "indisponivel") if request else "indisponivel"
        logging.getLogger(__name__).error(
            "Unexpected exception type=%s request_id=%s route=%s",
            type(exc).__name__, request_id, route,
        )
    return JSONResponse(
        status_code=500,
        content={"erro": {"codigo": "ERRO_INTERNO", "mensagem": "Erro interno."}},
    )


def registrar_erros(app):
    """Registers application exception handlers."""

    @app.exception_handler(OperationalError)
    @app.exception_handler(InterfaceError)
    async def banco_indisponivel(request: Request, exc: Exception):
        """Logs safe diagnostics and returns a retryable database response."""
        registrar_erro_postgres(exc, request)
        return JSONResponse(
            status_code=503,
            content={
                "erro": {
                    "codigo": "BANCO_INDISPONIVEL",
                    "mensagem": "Atendimento temporariamente indispon\u00edvel. Tente novamente.",
                }
            },
        )

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        """Converts an expected application error into the public JSON envelope."""

        return JSONResponse(
            status_code=exc.status,
            headers=exc.headers,
            content={"erro": {"codigo": exc.codigo, "mensagem": exc.mensagem}},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        """Preserves HTTP status without reflecting untrusted exception details."""

        return resposta_http(exc)

    @app.exception_handler(PsycopgError)
    async def postgres_error(request: Request, exc: PsycopgError):
        """Keeps database diagnostics internal and returns ERRO_INTERNO."""

        return erro_interno(exc, request)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        """Returns invalid field names without reflecting submitted values."""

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
                    "mensagem": "Dados da requisi\u00e7\u00e3o inv\u00e1lidos.",
                    "campos": campos,
                }
            },
        )
