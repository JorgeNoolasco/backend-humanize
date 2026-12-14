# Monta a aplicação FastAPI, configura proteção HTTP e administra o ciclo de vida do banco.

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config.db import pool
from src.config.env import settings
from src.routes.index import api_router
from src.middlewares.erros import registrar_erros
from fastapi.responses import JSONResponse
import logging

# O formato padrão de acesso do Uvicorn inclui IP; desative-o para não registrá-lo.
logging.getLogger('uvicorn.access').disabled = True


# Middleware ASGI que limita os bytes recebidos antes de entregar o corpo à aplicação.
class LimiteCorpo:
    # Guarda a próxima aplicação da cadeia e o tamanho máximo permitido.
    def __init__(self, app, limite=65536):
        self.app, self.limite = app, limite

    # Lê os blocos HTTP, rejeita corpos grandes e devolve os blocos ao próximo componente.
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        partes, tamanho = [], 0
        while True:
            mensagem = await receive()
            if mensagem["type"] != "http.request":
                return
            tamanho += len(mensagem.get("body", b""))
            if tamanho > self.limite:
                resposta = JSONResponse(status_code=413, content={"erro":{"codigo":"VALIDACAO","mensagem":"Corpo da requisição muito grande."}})
                return await resposta(scope, receive, send)
            partes.append(mensagem)
            if not mensagem.get("more_body", False):
                break
        # Reproduz os blocos já lidos para que a rota consiga consumir o mesmo corpo.
        async def replay():
            if partes:
                return partes.pop(0)
            return await receive()
        await self.app(scope, replay, send)


# Abre o pool na inicialização do servidor e o fecha durante o encerramento.
@asynccontextmanager
async def lifespan(app):
    pool.open()
    try:
        yield
    finally:
        pool.close()


app = FastAPI(title="EcoCaixas API", version="0.2.0", lifespan=lifespan,
              docs_url="/docs" if settings.enable_docs else None,
              openapi_url="/openapi.json" if settings.enable_docs else None)
app.add_middleware(LimiteCorpo)
app.add_middleware(CORSMiddleware, allow_origins=settings.origens_cors, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type", "X-Sessao-Token"])
app.include_router(api_router, prefix="/api")
registrar_erros(app)


# Acrescenta cabeçalhos de segurança e impede cache nas áreas com dados sensíveis.
@app.middleware("http")
async def headers_seguranca(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith(("/api/auth", "/api/solicitacoes", "/api/chat")):
        response.headers["Cache-Control"] = "no-store"
    return response


# Indica que o processo HTTP responde; esta verificação não consulta o banco.
@app.get("/health")
def health():
    return {"status": "ok"}
