# Cria o pool PostgreSQL na importação e disponibiliza conexões aos repositórios.

from contextlib import contextmanager
from psycopg_pool import ConnectionPool
from src.config.env import settings

# O pool abre na importação e tenta manter pelo menos uma conexão disponível.
# Nesta versão não há configuração explícita de dict_row nem fechamento no lifespan.
pool = ConnectionPool(conninfo=settings.database_url, min_size=1, max_size=10, open=True)

# Empresta uma conexão do pool e a devolve ao fim do bloco with.
@contextmanager
def get_db():
    with pool.connection() as conn:
        yield conn
