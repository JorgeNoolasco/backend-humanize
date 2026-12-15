"""Verifica a inicialização isolada com variáveis equivalentes às da Vercel."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SENHA_EXEMPLO = "segredo-ficticio-nao-deve-aparecer-no-log"
URL_EXEMPLO = (
    "postgresql://usuario:senha-ficticia-nao-deve-aparecer@localhost/banco"
    "?sslmode=verify-full"
)


def executar_inicializacao(tmp_path, alteracoes, codigo="import main"):
    """Executa uma importação nova, sem herdar variáveis da aplicação ou .env."""

    ambiente = {
        nome: os.environ[nome]
        for nome in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
        if nome in os.environ
    }
    ambiente.update(
        PYTHONPATH=str(ROOT),
        PYTHONUTF8="1",
        VERCEL="1",
        VERCEL_ENV="production",
        APP_ENV="development",
        DEBUG="false",
        JWT_SECRET=SENHA_EXEMPLO,
        DATABASE_URL=URL_EXEMPLO,
        AI_ENABLED="false",
    )
    for nome, valor in alteracoes.items():
        if valor is None:
            ambiente.pop(nome, None)
        else:
            ambiente[nome] = valor
    return subprocess.run(
        [sys.executable, "-c", codigo],
        cwd=tmp_path,
        env=ambiente,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )


def test_health_inicia_na_vercel_sem_banco_ou_ia(tmp_path):
    """Garante que health e middleware funcionem sem conectar a serviços externos."""

    codigo = """
import psycopg

def impedir_conexao(*args, **kwargs):
    raise AssertionError("health não deve conectar ao banco")

psycopg.connect = impedir_conexao
from fastapi.testclient import TestClient
import main
from src import routes
routes.limitar = lambda *args: None
routes.autenticar = lambda payload: {"email": payload.email}
with TestClient(main.app) as client:
    resposta = client.get("/api/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
    assert client.get("/api/health/ready").status_code == 401
    resposta = client.post("/api/auth/login", json={"email": "teste@example.com", "senha": "exemplo123"})
    assert resposta.status_code == 200
    assert resposta.json() == {"email": "teste@example.com"}
    assert client.post("/api/auth/login", content="a" * 33000).status_code == 413
"""
    resultado = executar_inicializacao(tmp_path, {}, codigo)
    assert resultado.returncode == 0, resultado.stderr
    assert "ambiente production" in resultado.stderr
    assert SENHA_EXEMPLO not in resultado.stderr
    assert "senha-ficticia-nao-deve-aparecer" not in resultado.stderr


def test_vercel_aceita_urls_do_neon_com_tls_verificado(tmp_path):
    """Valida a inicialização com URLs Neon direta e com pool de conexões."""

    resultado = executar_inicializacao(
        tmp_path,
        {
            "DATABASE_URL": "postgresql://usuario:a%40b@ep-teste-pooler.neon.tech/banco?sslmode=require&channel_binding=require",
            "DATABASE_URL_UNPOOLED": "postgresql://usuario:a%40b@ep-teste.neon.tech/banco?sslmode=verify-full&sslrootcert=%2Fca.crt",
        },
        """
import main
from contextlib import nullcontext
import certifi
import psycopg
from psycopg.conninfo import conninfo_to_dict
from src.config.db import get_db
from src.config.env import settings

pool = conninfo_to_dict(settings.database_url)
assert pool["sslmode"] == "verify-full"
assert pool["sslrootcert"] == certifi.where()
assert pool["channel_binding"] == "require"
assert pool["password"] == "a@b"
direta = conninfo_to_dict(settings.database_url_unpooled)
assert direta["sslmode"] == "verify-full"
assert direta["sslrootcert"] == "/ca.crt"

class Conexao:
    def execute(self, *args):
        pass

urls = []
def conectar(url, **kwargs):
    urls.append(url)
    return nullcontext(Conexao())

psycopg.connect = conectar
with get_db():
    pass
with get_db(direct=True):
    pass
assert urls == [settings.database_url, settings.database_url_unpooled]
""",
    )
    assert resultado.returncode == 0, resultado.stderr


@pytest.mark.parametrize(
    ("alteracoes", "diagnostico"),
    [
        ({"VERCEL_ENV": None}, "VERCEL_ENV"),
        ({"DEBUG": "true"}, "DEBUG"),
        ({"DEBUG": "valor-privado-ficticio"}, "DEBUG"),
        ({"JWT_SECRET": "curto"}, "JWT_SECRET"),
        ({"DATABASE_URL": ""}, "DATABASE_URL"),
        ({"DATABASE_URL": "postgresql://localhost/db?sslmode=require"}, "sslmode"),
        ({"DATABASE_URL": URL_EXEMPLO + "&sslmode=disable"}, "sslmode"),
        ({"DATABASE_URL": URL_EXEMPLO + "&sslmode="}, "sslmode"),
        (
            {
                "DATABASE_URL": "postgresql://usuario@ep-teste.neon.tech/db?sslmode=require&host=localhost"
            },
            "destino alternativo",
        ),
    ],
)
def test_configuracao_invalida_falha_com_log_seguro(tmp_path, alteracoes, diagnostico):
    """Mantém validações de segurança e não expõe os valores das variáveis."""

    resultado = executar_inicializacao(tmp_path, alteracoes)
    assert resultado.returncode != 0
    assert diagnostico in resultado.stderr
    assert SENHA_EXEMPLO not in resultado.stderr
    assert "senha-ficticia-nao-deve-aparecer" not in resultado.stderr
    assert "valor-privado-ficticio" not in resultado.stderr
    assert "input_value" not in resultado.stderr


def test_vercel_sem_variaveis_obrigatorias_informa_ambas(tmp_path):
    """Reproduz o deploy que recebe somente variáveis de sistema da Vercel."""

    resultado = executar_inicializacao(
        tmp_path,
        {"JWT_SECRET": None, "DATABASE_URL": None, "DEBUG": None, "AI_ENABLED": None},
    )
    assert resultado.returncode != 0
    assert "JWT_SECRET" in resultado.stderr
    assert "DATABASE_URL" in resultado.stderr
    assert "input_value" not in resultado.stderr


def test_dependencia_ausente_tem_diagnostico_seguro(tmp_path):
    """Identifica erro de importação sem registrar o conteúdo da exceção."""

    codigo = """
import builtins
original = builtins.__import__
def importar(nome, *args, **kwargs):
    if nome == "psycopg":
        raise ImportError("segredo-ficticio-da-excecao")
    return original(nome, *args, **kwargs)
builtins.__import__ = importar
import main
"""
    resultado = executar_inicializacao(tmp_path, {}, codigo)
    assert resultado.returncode != 0
    assert "Falha ao importar" in resultado.stderr
    assert "ImportError" in resultado.stderr
    assert "segredo-ficticio-da-excecao" not in resultado.stderr
