"""Inicia o servidor Uvicorn no ambiente local."""

# Ponto de entrada alternativo para iniciar o Uvicorn com as opções de ambiente.

import uvicorn

from src.config.env import settings

# Ao executar este arquivo como módulo, usa a porta configurada e recarrega em debug.
if __name__ == "__main__":
    uvicorn.run(
        "src.app:app", host="0.0.0.0", port=settings.port, reload=settings.debug
    )
