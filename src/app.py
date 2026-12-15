"""Monta a aplicação FastAPI, os middlewares e os roteadores."""

# O FastAPI recebe requisições e monta a aplicação ASGI.
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from src.config.env import settings
from src.routes import api_router, legacy_health
from src.middlewares.erros import registrar_erros

# A documentação interativa pode ser desligada pela configuração do ambiente.
app = FastAPI(
    title="Humanize API",
    version="2.0.0",
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)
# O CORS limita as origens permitidas; ele não substitui autenticação.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Idempotency-Key",
        "X-Session-Token",
    ],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Limita o corpo recebido e acrescenta cabeçalhos de segurança à resposta.

    Args:
        request: Requisição HTTP recebida pela aplicação.
        call_next: Próxima etapa da cadeia de middlewares.
    """

    # Verifica primeiro o tamanho declarado antes de consumir o corpo.
    length = request.headers.get("content-length")
    if length:
        try:
            if int(length) < 0 or int(length) > 32768:
                return JSONResponse(
                    status_code=413,
                    content={
                        "erro": {
                            "codigo": "PAYLOAD_GRANDE",
                            "mensagem": "Requisição muito grande.",
                        }
                    },
                )
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={
                    "erro": {
                        "codigo": "REQUISICAO_INVALIDA",
                        "mensagem": "Requisição inválida.",
                    }
                },
            )
    # Também mede os bytes recebidos quando Content-Length está ausente ou incorreto.
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 32768:
            return JSONResponse(
                status_code=413,
                content={
                    "erro": {
                        "codigo": "PAYLOAD_GRANDE",
                        "mensagem": "Requisição muito grande.",
                    }
                },
            )
    # Mantém o corpo disponível para os validadores e endpoints seguintes.
    request._body = bytes(body)
    response = await call_next(request)
    # Reduz interpretações inesperadas de conteúdo e impede cache de respostas.
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


# Registra as rotas centralizadas e preserva o caminho de saúde legado.
app.include_router(api_router)
app.add_api_route("/health", legacy_health, methods=["GET"], include_in_schema=False)
registrar_erros(app)
