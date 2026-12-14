# Verifica a configuração inicial, os erros padronizados e os cabeçalhos HTTP.

from fastapi.testclient import TestClient
from src.app import app
from src.config.db import pool
from src.config.env import Settings
import pytest


# Confere que importar a aplicação não abre o pool automaticamente.
def test_pool_nao_abre_na_importacao():
    assert pool.closed


# Confere que segredos JWT inadequados causam erro de configuração.
def test_configuracao_recusa_segredo_fraco():
    with pytest.raises(ValueError):
        Settings(database_url="postgresql://localhost/test", jwt_secret="CHANGE-ME")


# Verifica formato de erros e o cabeçalho de proteção contra interpretação de conteúdo.
def test_erros_e_headers():
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/rota-inexistente")
    assert response.status_code == 404
    assert response.json()["erro"]["codigo"] == "NAO_ENCONTRADO"
    assert response.headers["x-content-type-options"] == "nosniff"
    response = client.post("/api/auth/login", json={})
    assert response.status_code == 400
    assert response.json()["erro"]["codigo"] == "VALIDACAO"


# Verifica: hash recomendado argon2id.
def test_hash_recomendado_argon2id():
    from src.utils.security import gerar_hash_senha, verificar_senha
    senha = 'somente-um-exemplo-de-teste'
    hash_gerado = gerar_hash_senha(senha)
    assert hash_gerado.startswith('$argon2id$')
    assert verificar_senha(senha, hash_gerado)
