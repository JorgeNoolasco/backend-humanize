from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config.db import pool
from src.config.env import settings
from src.routes.index import api_router
from src.middlewares.erros import registrar_erros


@asynccontextmanager
async def lifespan(app):
    pool.open()
    try:
        yield
    finally:
        pool.close()


app = FastAPI(title="EcoCaixas API", version="0.1.0", lifespan=lifespan,
              docs_url="/docs" if settings.enable_docs else None,
              openapi_url="/openapi.json" if settings.enable_docs else None)
app.add_middleware(CORSMiddleware, allow_origins=settings.origens_cors, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])
app.include_router(api_router, prefix="/api")
registrar_erros(app)


@app.middleware("http")
async def headers_seguranca(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith(("/api/auth", "/api/solicitacoes")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}
