from fastapi.testclient import TestClient
from src.app import app
from src.services.whatsapp_service import montar_link
from urllib.parse import unquote


def test_aceite_e_telefone():
    client = TestClient(app)
    body = {"nome_cliente":"Cliente Fictício", "telefone":"31900000000", "aceite_lgpd":False, "relatorio":{"tipo_solicitacao":"outro"}}
    assert client.post("/api/solicitacoes", json=body).status_code == 400
    body["aceite_lgpd"] = True
    body["telefone"] = "telefone inválido"
    assert client.post("/api/solicitacoes", json=body).status_code == 400


def test_whatsapp_cliente_e_primeiro_nome():
    url = montar_link("31900000000", "Cliente Fictício", "drenagem")
    assert url.startswith("https://wa.me/5531900000000?text=")
    assert "Cliente" in unquote(url)
    assert "Fictício" not in unquote(url)
