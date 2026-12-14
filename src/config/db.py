# Centraliza o pool PostgreSQL e o empréstimo de conexões aos repositórios.

from contextlib import contextmanager
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from src.config.env import settings

pool = ConnectionPool(conninfo=settings.database_url, min_size=1, max_size=10,
                      kwargs={"row_factory": dict_row, "options": "-c timezone=UTC"}, open=False)


# Empresta uma conexão do pool e a devolve ao fim do bloco with.
@contextmanager
def get_db():
    with pool.connection() as conn:
        yield conn
