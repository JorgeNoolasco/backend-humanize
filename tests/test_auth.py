# Verifica comportamento do login, autenticação e limite de tentativas.

from fastapi.testclient import TestClient
from src.app import app
from src.services import auth_service as auth_controller
from src.utils.security import gerar_hash_senha


# Simula usuário inexistente e confirma que a sexta tentativa é bloqueada.
def test_login_e_limite(banco_teste):
    auth_controller._falhas.clear()
    client = TestClient(app)
    for _ in range(5):
        r = client.post("/api/auth/login", json={"email": "teste@example.com", "senha": "senha-invalida"})
        assert r.status_code == 401
    assert client.post("/api/auth/login", json={"email": "teste@example.com", "senha": "senha-invalida"}).status_code == 429


# Simula credenciais válidas e verifica que o hash não aparece na resposta.
def test_login_oculta_hash(banco_teste):
    with banco_teste.connection() as conn:
        conn.execute("INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,'admin')", ('Demo','demo@example.com',gerar_hash_senha('senha-ficticia-123')))
    response = TestClient(app).post("/api/auth/login", json={"email": "demo@example.com", "senha": "senha-ficticia-123"})
    assert response.status_code == 200
    assert "senha_hash" not in response.text


# Confirma que a identificação do usuário exige autenticação.
def test_me_sem_token():
    response = TestClient(app).get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["erro"]["codigo"] == "NAO_AUTENTICADO"


# Confirma a rejeição de tokens expirados ou inválidos.
def test_token_expirado_e_adulterado():
    import jwt
    from datetime import datetime, timedelta, timezone
    from src.config.env import settings
    client = TestClient(app)
    token = jwt.encode({"sub":"1", "exp":datetime.now(timezone.utc)-timedelta(seconds=1)}, settings.jwt_secret, algorithm="HS256")
    assert client.get("/api/auth/me",headers={"Authorization":"Bearer " + token}).status_code == 401
    assert client.get("/api/auth/me",headers={"Authorization":"Bearer token.invalido.x"}).status_code == 401
