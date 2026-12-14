# Exercita os limites do chat e as respostas simuladas do provedor de IA.

from fastapi.testclient import TestClient
from src.app import app
from src.services import chat_service, ia_service
from src.middlewares.limite_chat import _historico


# Exercita o motor anterior isoladamente, com resposta controlada da IA.
def client(monkeypatch, resposta):
    _historico.clear()
    monkeypatch.setattr(chat_service, 'turno', chat_service._turno_com_ia)
    monkeypatch.setattr(ia_service, "consultar_ia", lambda _: resposta)
    return TestClient(app)


# Confere encaminhamento para saída inválida e as regras do histórico.
def test_fallback_e_limites(banco_teste, monkeypatch):
    c = client(monkeypatch, "json inválido")
    h = [{"remetente":"cliente", "conteudo":"Preciso de ajuda"}]
    assert c.post("/api/chat", json={"historico":h}).json()["tipo"] == "encaminhar"
    h = [{"remetente":"cliente", "conteudo":"Teste"} for _ in range(9)]
    assert c.post("/api/chat", json={"historico":h}).status_code == 429
    assert c.post("/api/chat", json={"historico":[{"remetente":"ia", "conteudo":"Olá"}]}).status_code == 400


# Confere o relatório na oitava mensagem e o encaminhamento diante de preço.
def test_oitava_pergunta_e_preco_encaminham(banco_teste, monkeypatch):
    c = client(monkeypatch, '{"mensagem":"Qual a medida?"}')
    h = [{"remetente":"cliente", "conteudo":"Teste"} for _ in range(8)]
    assert c.post("/api/chat", json={"historico":h}).json()["tipo"] == "relatorio"
    monkeypatch.setattr(ia_service, "consultar_ia", lambda _: '{"mensagem":"Custa R$ 10"}')
    assert c.post("/api/chat", json={"historico":h[:1]}).json()["tipo"] == "encaminhar"


# Confere que o relatório remove IDs desconhecidos e exige atendimento humano.
def test_relatorio_filtra_produtos(banco_teste, monkeypatch):
    c = client(monkeypatch, '{"mensagem":"Pronto.","dados":{"produtos_relacionados":[999]},"triagem_concluida":true}')
    r = c.post("/api/chat", json={"historico":[{"remetente":"cliente", "conteudo":"Drenagem"}]}).json()
    assert r["relatorio"]["produtos_interesse"] == []
    assert r["relatorio"]["encaminhar_funcionario"] is True
    assert "telefone" in r["mensagem"]


# Simula timeout e verifica as duas tentativas antes do encaminhamento.
def test_timeout_tenta_duas_vezes(banco_teste, monkeypatch):
    import httpx
    c = client(monkeypatch, "")
    tentativas = []
    # Registra a tentativa e simula uma falha de tempo esgotado do provedor.
    def indisponivel(_):
        tentativas.append(1)
        raise httpx.TimeoutException("timeout")
    monkeypatch.setattr(ia_service, "consultar_ia", indisponivel)
    r = c.post("/api/chat", json={"historico":[{"remetente":"cliente", "conteudo":"Drenagem"}]})
    assert r.json()["tipo"] == "encaminhar"
    assert len(tentativas) == 2
