from contextlib import contextmanager
from psycopg_pool import ConnectionPool
from src.config.env import settings

# Pool aberto na inicialização do módulo para disponibilizar conexões às rotas.
pool = ConnectionPool(conninfo=settings.database_url, min_size=1, max_size=10, open=True)

@contextmanager
def get_db():
    with pool.connection() as conn:
        yield conn
