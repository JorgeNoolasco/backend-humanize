from contextlib import contextmanager
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from src.config.env import settings

pool = ConnectionPool(conninfo=settings.database_url, min_size=1, max_size=10,
                      kwargs={"row_factory": dict_row, "options": "-c timezone=UTC"}, open=False)


@contextmanager
def get_db():
    with pool.connection() as conn:
        yield conn
