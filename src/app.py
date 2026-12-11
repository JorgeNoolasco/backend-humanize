from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config.env import settings
from src.routes.index import api_router
from src.middlewares.erros import registrar_erros

app = FastAPI(title="EcoCaixas API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(api_router, prefix="/api")
registrar_erros(app)

@app.get("/health")
def health():
    return {"status": "ok"}
