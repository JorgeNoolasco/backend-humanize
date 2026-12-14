# Agrupa os roteadores sob seus prefixos, que serão incluídos em /api.

from fastapi import APIRouter
from src.routes.catalogo_routes import router as catalogo
from src.routes.chat_routes import router as chat
from src.routes.solicitacoes_routes import router as solicitacoes
from src.routes.auth_routes import router as auth
from src.routes.admin_routes import router as admin

# Cada sub-roteador agrupa uma área; app.py adiciona /api antes destes prefixos.
api_router = APIRouter()
api_router.include_router(catalogo, prefix="/catalogo", tags=["Catálogo"])
api_router.include_router(chat, prefix="/chat", tags=["Chat"])
api_router.include_router(solicitacoes, prefix="/solicitacoes", tags=["Solicitações"])
api_router.include_router(auth, prefix="/auth", tags=["Autenticação"])
api_router.include_router(admin, prefix="/admin", tags=["Administração"])
