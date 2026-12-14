# Monta a aplicação FastAPI, configura CORS e registra as rotas e os tratadores de erro.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config.env import settings
from src.routes.index import api_router
from src.middlewares.erros import registrar_erros

# A instância reúne a documentação automática, os middlewares e os roteadores.
app = FastAPI(title="EcoCaixas API", version="1.0.0")
# CORS informa ao navegador quais origens podem fazer chamadas com credenciais.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
# Todas as rotas do roteador recebem /api antes dos seus próprios caminhos.
app.include_router(api_router, prefix="/api")
# Associa os tratadores de exceção definidos em middlewares/erros.py à aplicação.
registrar_erros(app)

# Retorna um indicador simples de que a aplicação HTTP está respondendo.
@app.get("/health")
def health():
    return {"status": "ok"}
