# Agrupa os roteadores no prefixo /api e registra os caminhos alternativos.

from fastapi import APIRouter
from src.routes.catalogo_routes import router as catalogo
from src.routes.chat_routes import router as chat
from src.routes.solicitacoes_routes import router as solicitacoes
from src.routes.auth_routes import router as auth
from src.routes.admin_routes import router as admin

api_router = APIRouter()
api_router.include_router(catalogo, tags=["Catálogo"])
api_router.include_router(catalogo, prefix="/catalogo", include_in_schema=False)
api_router.include_router(chat, prefix="/chat", tags=["Chat"])
api_router.include_router(solicitacoes, prefix="/solicitacoes", tags=["Solicitações"])
api_router.include_router(auth, prefix="/auth", tags=["Autenticação"])
api_router.include_router(admin, tags=["Administração"])
api_router.include_router(admin, prefix="/admin", include_in_schema=False)
