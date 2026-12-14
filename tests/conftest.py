# Prepara configurações fictícias e um banco isolado para os testes de integração.

import os
from urllib.parse import urlparse, unquote
import pytest

# Valores fictícios, sem conexão automática com banco durante a coleta.
os.environ.setdefault("DATABASE_URL", "postgresql://localhost/ecocaixas_test")
os.environ.setdefault("JWT_SECRET", "teste-local-segredo-longo-sem-valor-real-1234")
os.environ["DEBUG"] = "false"


# Confere duas vezes o nome do banco, recria os dados de teste e troca o pool durante cada caso.
@pytest.fixture
def banco_teste(monkeypatch):
    from dotenv import dotenv_values
    url = os.environ.get("TEST_DATABASE_URL") or dotenv_values(".env").get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL não configurada")
    nome = unquote(urlparse(url).path.lstrip("/"))
    if "test" not in nome.lower():
        pytest.fail("TEST_DATABASE_URL deve identificar um banco cujo nome contenha test")
    import psycopg
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool
    from pathlib import Path
    with psycopg.connect(url, row_factory=dict_row) as conn:
        atual = conn.execute("SELECT current_database() AS nome").fetchone()["nome"]
        if atual != nome or "test" not in atual.lower():
            pytest.fail("Conexão aponta para banco diferente ou sem test no nome")
        # O teste executa esquema do zero no banco isolado, inclusive após mudança de versão.
        conn.execute("DROP TABLE IF EXISTS relatorios, chat_sessoes CASCADE")
        conn.execute(Path("database/schema.sql").read_text(encoding="utf-8"), prepare=False)
        conn.execute("TRUNCATE usuarios,aplicacoes,categorias,produtos,produto_aplicacoes,solicitacoes,solicitacao_produto,relatorios,chat_sessoes RESTART IDENTITY CASCADE")
        conn.execute(Path("database/seed.sql").read_text(encoding="utf-8"), prepare=False)
        conn.commit()
    import src.config.db as db
    pool = ConnectionPool(url, kwargs={"row_factory":dict_row, "options":"-c timezone=UTC"}, min_size=1, max_size=3, open=True)
    monkeypatch.setattr(db, "pool", pool)
    try:
        yield pool
    finally:
        pool.close()
