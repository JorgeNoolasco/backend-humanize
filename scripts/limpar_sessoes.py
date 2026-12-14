"""Limpeza agendável das sessões expiradas e de metadados fora da retenção."""
from src.config.db import pool, get_db
from src.config.env import settings
from src.repositories.sessoes_repository import limpar


# Abre o pool, executa a limpeza e fecha as conexões.
def main():
    pool.open()
    try:
        with get_db() as conn:
            limpar(conn, settings.chat_retencao_metadados_dias)
            conn.commit()
    finally:
        pool.close()


if __name__ == '__main__':
    main()
