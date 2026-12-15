"""Remove sessões e registros de limite que já expiraram."""

from src.config.db import get_db


def main():
    """Exclui sessões expiradas e registros antigos de limite."""

    # A limpeza física é executada explicitamente, fora do início da aplicação.
    with get_db(direct=True) as conn:
        conn.execute("DELETE FROM sessoes_chat WHERE expira_em <= now()")
        conn.execute(
            "DELETE FROM rate_limits WHERE janela < now() - interval '2 hours'"
        )
    print("Limpeza concluída.")


if __name__ == "__main__":
    main()
