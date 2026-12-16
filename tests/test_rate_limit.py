from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.config.env import Settings, settings
from src.middlewares import limite_chat
from src.repositories import solicitacoes_repository as repo
from src.routes import criar_solicitacao
from src.utils.app_error import AppError
from src.validators.solicitacao_validator import SolicitacaoInput
from src.app import app


class FakeCursor:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, row=None):
        self.row = row
        self.query = None
        self.params = None

    def execute(self, query, params=()):
        self.query = query
        self.params = params
        return FakeCursor(self.row)


class FakeRequest:
    def __init__(self, headers=None, host="203.0.113.9"):
        self.headers = headers or {}
        self.client = SimpleNamespace(host=host) if host else None


def test_rate_limit_sql_uses_sha256_and_retorna_retry_after(caplog):
    conn = FakeConnection({"total": 6, "retry_after": 1274})
    raw_key = "solicitacao:203.0.113.44"

    with pytest.raises(AppError) as error:
        limite_chat.limitar(raw_key, 5, conn=conn, escopo="solicitacao")

    assert error.value.status == 429
    assert error.value.codigo == "LIMITE_ATINGIDO"
    assert error.value.headers == {"Retry-After": "1274"}
    assert conn.params == (limite_chat.hashlib.sha256(raw_key.encode()).hexdigest(),)
    assert "ON CONFLICT(chave,janela) DO UPDATE" in conn.query
    assert "rate_limit_blocked escopo=solicitacao" in caplog.text
    assert "203.0.113.44" not in caplog.text
    assert conn.params[0] not in caplog.text


def test_rate_limit_permite_ate_o_limite():
    conn = FakeConnection({"total": 5, "retry_after": 1800})
    limite_chat.limitar("chat:203.0.113.1", 5, conn=conn)
    assert conn.query is not None


def test_ip_vercel_aceita_apenas_ip_unico_confiavel(monkeypatch):
    monkeypatch.setattr(settings, "vercel", "1")
    monkeypatch.setattr(settings, "trust_vercel_forwarded_ip", True)
    assert limite_chat.ip_request(
        FakeRequest({"x-forwarded-for": "2001:db8::1"})
    ) == "2001:db8::1"
    assert limite_chat.ip_request(
        FakeRequest({"x-forwarded-for": "198.51.100.1, 203.0.113.2"}, "192.0.2.7")
    ) == "192.0.2.7"
    assert limite_chat.ip_request(
        FakeRequest({"x-forwarded-for": "attacker, 203.0.113.2"}, "192.0.2.7")
    ) == "192.0.2.7"



def test_ip_prefere_cabecalho_vercel_assinado_pela_plataforma(monkeypatch):
    monkeypatch.setattr(settings, "vercel", "1")
    monkeypatch.setattr(settings, "trust_vercel_forwarded_ip", True)
    request = FakeRequest({
        "x-vercel-forwarded-for": "198.51.100.8",
        "x-forwarded-for": "198.51.100.8, 10.0.0.1",
    }, "192.0.2.7")
    assert limite_chat.ip_request(request) == "198.51.100.8"


def test_ip_forwarded_nao_e_confiado_fora_da_vercel(monkeypatch):
    monkeypatch.setattr(settings, "vercel", "")
    monkeypatch.setattr(settings, "trust_vercel_forwarded_ip", True)
    assert limite_chat.ip_request(
        FakeRequest({"x-forwarded-for": "198.51.100.99"}, "192.0.2.7")
    ) == "192.0.2.7"


def test_idempotencia_invalida_nao_chama_service(monkeypatch):
    monkeypatch.setattr(
        "src.routes.solicitacoes.criar",
        lambda *args: pytest.fail("solicitacao nao deve ser encaminhada"),
    )
    payload = SolicitacaoInput(
        nome_cliente="Cliente Teste", telefone="31999990000", consentimento_dados=True
    )
    with pytest.raises(AppError) as error:
        criar_solicitacao(payload, FakeRequest(), "curta")
    assert error.value.status == 422
    assert error.value.codigo == "IDEMPOTENCIA_INVALIDA"


def test_reenvio_idempotente_retorna_existente_sem_consumir_rate_limit(monkeypatch):
    dados = {"nome_cliente": "Cliente Teste", "telefone": "31999990000"}
    row = {
        "id": 41,
        "nome_cliente": "Cliente Teste",
        "status": "nova",
        "criado_em": "agora",
        "idempotency_digest": repo._digest(dados),
    }

    class Conn:
        def execute(self, query, params=()):
            if "SELECT id,nome_cliente,status,criado_em,idempotency_digest" in query:
                return FakeCursor(row.copy())
            return FakeCursor()

    @contextmanager
    def fake_db():
        yield Conn()

    monkeypatch.setattr(repo, "get_db", fake_db)
    monkeypatch.setattr(
        repo, "limitar", lambda *args, **kwargs: pytest.fail("retry idempotente contou")
    )

    resultado = repo.criar(dados, "chave-idempotente-123456", "203.0.113.8", 20)
    assert resultado["id"] == 41


def test_limites_separados_por_ambiente():
    dev = Settings(app_env="development")
    prod = Settings(
        app_env="production",
        database_url="postgresql://user:pass@db.example.test/app?sslmode=verify-full",
        jwt_secret="s" * 40,
        solicitacao_rate_limit_production_per_hour=17,
    )
    assert dev.limite_solicitacoes_por_hora == 100
    assert prod.limite_solicitacoes_por_hora == 17


def test_frontend_recebe_envelope_429_e_retry_after(monkeypatch):
    monkeypatch.setattr("src.routes.ip_request", lambda request: "203.0.113.5")
    monkeypatch.setattr(
        "src.routes.settings",
        SimpleNamespace(limite_solicitacoes_por_hora=20),
    )

    def rejeitar(*args):
        raise AppError(
            "Limite de requisicoes atingido.", 429, "LIMITE_ATINGIDO",
            headers={"Retry-After": "321"},
        )

    monkeypatch.setattr("src.routes.solicitacoes.criar", rejeitar)
    response = TestClient(app).post(
        "/api/solicitacoes",
        json={
            "nome_cliente": "Cliente Teste",
            "telefone": "31999990000",
            "consentimento_dados": True,
        },
        headers={"Idempotency-Key": "chave-idempotente-123456"},
    )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "321"
    assert response.json() == {
        "erro": {
            "codigo": "LIMITE_ATINGIDO",
            "mensagem": "Limite de requisicoes atingido.",
        }
    }


def test_payload_invalido_nao_chega_ao_rate_limit_ou_service(monkeypatch):
    monkeypatch.setattr(
        "src.routes.ip_request",
        lambda request: pytest.fail("payload invalido nao deve consumir limite"),
    )
    monkeypatch.setattr(
        "src.routes.solicitacoes.criar",
        lambda *args: pytest.fail("payload invalido nao deve chegar ao service"),
    )
    response = TestClient(app).post(
        "/api/solicitacoes",
        json={
            "nome_cliente": "Cliente Teste",
            "telefone": "123",
            "consentimento_dados": True,
        },
        headers={"Idempotency-Key": "chave-idempotente-123456"},
    )
    assert response.status_code == 422
