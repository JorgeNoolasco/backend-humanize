from fastapi.testclient import TestClient
from src.app import app
from src.controllers import auth_controller
from src.utils.security import gerar_hash_senha


def test_login_e_limite(monkeypatch):
    auth_controller._falhas.clear()
    monkeypatch.setattr(auth_controller, "buscar_por_email", lambda email: None)
    client = TestClient(app)
    for _ in range(5):
        r = client.post("/api/auth/login", json={"email": "teste@example.com", "senha": "senha-invalida"})
        assert r.status_code == 401
    assert client.post("/api/auth/login", json={"email": "teste@example.com", "senha": "senha-invalida"}).status_code == 429


def test_login_oculta_hash(monkeypatch):
    monkeypatch.setattr(auth_controller, "buscar_por_email", lambda email: {"id": 1, "nome": "Demo", "perfil": "admin", "ativo": True, "senha_hash": gerar_hash_senha("senha-ficticia-123")})
    response = TestClient(app).post("/api/auth/login", json={"email": "demo@example.com", "senha": "senha-ficticia-123"})
    assert response.status_code == 200
    assert "senha_hash" not in response.text


def test_me_sem_token():
    response = TestClient(app).get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["erro"]["codigo"] == "NAO_AUTENTICADO"
