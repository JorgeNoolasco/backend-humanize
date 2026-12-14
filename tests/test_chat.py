from fastapi.testclient import TestClient
from src.app import app
from src.controllers import chat_controller
from src.middlewares.limite_chat import _historico


def client(monkeypatch, resposta):
    _historico.clear()
    monkeypatch.setattr(chat_controller, "resumo_catalogo", lambda: [])
    monkeypatch.setattr(chat_controller, "consultar_ia", lambda _: resposta)
    return TestClient(app)


def test_fallback_e_limites(monkeypatch):
    c = client(monkeypatch, "json inválido")
    h = [{"remetente":"cliente", "conteudo":"Preciso de ajuda"}]
    assert c.post("/api/chat", json={"historico":h}).json()["tipo"] == "encaminhar"
    h = [{"remetente":"cliente", "conteudo":"Teste"} for _ in range(9)]
    assert c.post("/api/chat", json={"historico":h}).status_code == 429
    assert c.post("/api/chat", json={"historico":[{"remetente":"ia", "conteudo":"Olá"}]}).status_code == 400


def test_oitava_pergunta_e_preco_encaminham(monkeypatch):
    c = client(monkeypatch, '{"tipo":"pergunta","mensagem":"Qual a medida?"}')
    h = [{"remetente":"cliente", "conteudo":"Teste"} for _ in range(8)]
    assert c.post("/api/chat", json={"historico":h}).json()["tipo"] == "encaminhar"
    monkeypatch.setattr(chat_controller, "consultar_ia", lambda _: '{"tipo":"pergunta","mensagem":"Custa R$ 10"}')
    assert c.post("/api/chat", json={"historico":h[:1]}).json()["tipo"] == "encaminhar"


def test_relatorio_filtra_produtos(monkeypatch):
    c = client(monkeypatch, '{"tipo":"relatorio","mensagem":"Pronto.","relatorio":{"produtos_interesse":[999],"encaminhar_funcionario":false}}')
    r = c.post("/api/chat", json={"historico":[{"remetente":"cliente", "conteudo":"Drenagem"}]}).json()
    assert r["relatorio"]["produtos_interesse"] == []
    assert r["relatorio"]["encaminhar_funcionario"] is True
    assert "telefone" in r["mensagem"]


def test_timeout_tenta_duas_vezes(monkeypatch):
    import httpx
    c = client(monkeypatch, "")
    tentativas = []
    def indisponivel(_):
        tentativas.append(1)
        raise httpx.TimeoutException("timeout")
    monkeypatch.setattr(chat_controller, "consultar_ia", indisponivel)
    r = c.post("/api/chat", json={"historico":[{"remetente":"cliente", "conteudo":"Drenagem"}]})
    assert r.json()["tipo"] == "encaminhar"
    assert len(tentativas) == 2
