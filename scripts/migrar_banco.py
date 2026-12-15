"""Aplica o esquema base e as migrations ainda não registradas."""

from pathlib import Path

from src.config.db import get_db


def main():
    """Aplica o esquema base e registra as migrations ainda não executadas."""

    with get_db(direct=True) as conn:
        # O bloqueio evita que duas execuções apliquem migrations ao mesmo tempo.
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (61584012,))
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
        # Baseline é idempotente e não remove dados existentes.
        conn.execute(Path("database/schema.sql").read_text(encoding="utf-8"))
        # Cada arquivo só é executado quando sua versão ainda não está registrada.
        for path in sorted(Path("database/migrations").glob("*.sql")):
            if not conn.execute(
                "SELECT 1 FROM schema_migrations WHERE version=%s", (path.name,)
            ).fetchone():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute(
                    "INSERT INTO schema_migrations(version) VALUES (%s)", (path.name,)
                )
    print("Migrações aplicadas.")


if __name__ == "__main__":
    main()
