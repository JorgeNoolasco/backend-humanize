"""Testa validações, rotas e integrações com dependências simuladas."""

import os

os.environ["DEBUG"] = "false"
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from src.app import app
from src.validators.solicitacao_validator import SolicitacaoInput
from src.services.privacy_service import filtrar
from src.services.whatsapp_service import link_cliente
from src.config.env import Settings
from src.utils.app_error import AppError
from src import routes as catalogo_routes

client = TestClient(app)


def test_health_and_legacy_chat():
    """Confere a rota de saúde e a rejeição do chat legado."""

    assert client.get("/api/health").json() == {"status": "ok"}
    assert (
        client.post("/api/chat/mensagens", json={"mensagem": "oi"}).status_code == 410
    )


def test_consentimento_estrito():
    """Rejeita consentimento ausente ou diferente de booleano verdadeiro."""

    base = {"nome_cliente": "Joana Silva", "telefone": "11999999999"}
    for valor in (False, None, "true", 1):
        with pytest.raises(ValidationError):
            SolicitacaoInput(**base, consentimento_dados=valor)
    with pytest.raises(ValidationError):
        SolicitacaoInput(**base)
    assert SolicitacaoInput(**base, consentimento_dados=True).consentimento_dados

def test_privacidade_dados_conhecidos_e_medidas():
    """Verifica a filtragem de dados conhecidos e preservação de medidas."""

    msg = filtrar(
        "Joana Silva, joana@example.com, (11) 99999-9999, CPF 123.456.789-01; caixa 50 x 60 cm",
        {"nome_cliente": "Joana Silva"},
    )
    assert (
        "Joana Silva" not in msg
        and "joana@example.com" not in msg
        and "99999-9999" not in msg
        and "123.456.789-01" not in msg
    )
    assert "50 x 60 cm" in msg
    with pytest.raises(AppError):
        filtrar("Meu endere\u00e7o \u00e9 Rua A, 123")
    contexto = "Sou o síndico. Moro em um condomínio com passagem de carros na rua."
    assert filtrar(contexto) == contexto
    contexto = "Canaleta na rua do condomínio, 30 cm de largura."
    assert filtrar(contexto, {"nome_cliente": "Ana"}) == contexto


def test_whatsapp():
    """Confere a normalização do número e a codificação de mensagens."""

    assert link_cliente("(11) 99999-9999") == "https://wa.me/5511999999999"
    assert (
        link_cliente("+55 (11) 99999-9999", "Olá & você")
        == "https://wa.me/5511999999999?text=Ol%C3%A1%20%26%20voc%C3%AA"
    )
    assert link_cliente("123") is None


def test_producao_exige_configuracao():
    """Rejeita configuração insegura nos ambientes protegidos."""

    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            database_url="",
            jwt_secret="CHANGE-ME",
            _env_file=None,
        )
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            database_url="postgresql://db/test?sslmode=disable",
            jwt_secret="a" * 40,
            _env_file=None,
        )


def test_comparacao_valida_categoria_e_ocultos(monkeypatch):
    """Valida categoria, duplicatas e produtos ocultos na comparação.

    Args:
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    products = {
        "um": {"id": 1, "categoria_id": 1},
        "dois": {"id": 2, "categoria_id": 1},
        "tres": {"id": 3, "categoria_id": 2},
    }
    monkeypatch.setattr(catalogo_routes.catalogo.repo, "buscar_produto", products.get)
    assert client.get("/api/catalogo/comparar?produtos=um,dois").status_code == 200
    assert client.get("/api/catalogo/comparar?produtos=um,um").status_code == 422
    assert client.get("/api/catalogo/comparar?produtos=um,tres").status_code == 422
    assert client.get("/api/catalogo/comparar?produtos=um,oculto").status_code == 404


def test_payload_limite():
    """Rejeita um corpo de requisição acima do tamanho permitido."""

    assert client.post("/api/chat/mensagens", content="x" * 33000).status_code == 413


def test_provider_estruturado_e_timeout(monkeypatch):
    """Testa JSON estruturado e timeout com provedor simulado.

    Args:
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    from src.services import ia_service
    import httpx

    monkeypatch.setattr(ia_service.settings, "ai_enabled", True)
    monkeypatch.setattr(ia_service.settings, "ai_provider", "openai_compatible")
    monkeypatch.setattr(ia_service.settings, "ai_api_key", "test")
    monkeypatch.setattr(ia_service.settings, "ai_model", "test")
    monkeypatch.setattr(ia_service, "_url", lambda: "https://example.com")

    async def fake_post(*a, **k):
        """Retorna uma resposta estruturada de provedor para o teste.

        Args:
            a: Argumentos posicionais recebidos pela função simulada.
            k: Argumentos nomeados recebidos pela função simulada.
        """

        import json

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "resposta": "Olá",
                                    "triagem": ia_service.Triagem().model_dump(),
                                }
                            )
                        }
                    }
                ]
            },
            request=httpx.Request("POST", "https://example.com"),
        )

    monkeypatch.setattr(ia_service, "_post", fake_post)
    assert ia_service.consultar_ia([])["triagem"]["informacoes_pendentes"] == []

    async def fail(*a, **k):
        """Simula um timeout do provedor para o teste.

        Args:
            a: Argumentos posicionais recebidos pela função simulada.
            k: Argumentos nomeados recebidos pela função simulada.
        """

        raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(ia_service, "_post", fail)
    with pytest.raises(AppError) as exc:
        ia_service.consultar_ia([])
    assert exc.value.status == 503


def test_dados_conhecidos_nao_chegam_ao_prompt(monkeypatch):
    """Verifica que dados de contato conhecidos são filtrados do prompt.

    Args:
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    from src.services import prompt_service

    monkeypatch.setattr(
        prompt_service,
        "recuperar_contexto",
        lambda *a: {"produtos": [{"slug": "caixa", "descricao": "Caixa instalada na rua"}]},
    )
    mensagem = filtrar(
        "Joana Silva, joana@example.com, (11) 99999-9999, preciso de uma caixa 50 x 60 cm",
        {"nome_cliente": "Joana Silva"},
    )
    corpo = str(prompt_service.montar_prompt(mensagem))
    assert (
        "Joana Silva" not in corpo
        and "joana@example.com" not in corpo
        and "99999-9999" not in corpo
    )
    assert "50 x 60 cm" in corpo
    assert "Caixa instalada na rua" in corpo
    assert "ecocaixas" in corpo.casefold()


def test_permissoes_de_admin():
    """Impede que um funcionário acesse a lista administrativa."""

    from src.middlewares.autenticar import usuario_atual

    app.dependency_overrides[usuario_atual] = lambda: {"id": 1, "perfil": "funcionario"}
    try:
        assert client.get("/api/admin/produtos").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_todos_modulos_importaveis():
    """Verifica a importação dos módulos pertencentes ao pacote."""

    import importlib
    import pkgutil
    import src

    for module in pkgutil.walk_packages(src.__path__, "src."):
        importlib.import_module(module.name)


def test_rotas_centralizadas_e_legadas():
    """Confere o entrypoint e os caminhos HTTP preservados."""

    from pathlib import Path
    import main
    import src.routes

    assert Path(src.routes.__file__).name == "routes.py"
    assert main.app is app and client.get("/health").status_code == 200
    expected = {
        "/api/health",
        "/api/auth/login",
        "/api/auth/eu",
        "/api/catalogo/produtos",
        "/api/catalogo/comparar",
        "/api/chat/sessoes",
        "/api/chat/sessoes/{sid}/mensagens",
        "/api/solicitacoes",
        "/api/solicitacoes/contagem",
        "/api/solicitacoes/{solicitacao_id}",
        "/api/admin/produtos",
        "/api/admin/equipe",
    }
    assert expected.issubset(app.openapi()["paths"])
    schema = app.openapi()["paths"]
    assert "put" in schema["/api/chat/sessoes/{sid}/contato"]
    consent = schema["/api/chat/sessoes/{sid}/consentimento"]["post"]
    assert "antes de enviar contato ou mensagens" in consent["description"]
    assert "before_ai" in schema["/api/chat/sessoes/{sid}/contato"]["post"]["description"]


def test_vercel_ambiente_nao_pode_ser_falsamente_development():
    """Testa a detecção de ambiente e a allowlist da IA."""

    with pytest.raises(ValidationError):
        Settings(
            vercel="1",
            vercel_env="production",
            app_env="development",
            debug=True,
            _env_file=None,
        )
    with pytest.raises(ValidationError):
        Settings(vercel="1", vercel_env="", app_env="development", _env_file=None)
    with pytest.raises(ValidationError):
        Settings(
            ai_enabled=True,
            ai_api_url="https://malicioso.example/v1",
            ai_api_key="x",
            ai_model="x",
            ai_allowed_hosts="api.x.ai",
            _env_file=None,
        )


def test_filtro_dados_desconhecidos_e_variacoes():
    """Exercita variações de nomes e padrões pessoais sensíveis."""

    assert "Joana" not in filtrar(
        "Joana precisa de 20 cm", {"nome_cliente": "Joana Silva"}
    )
    assert "12.345.678-9" not in filtrar("Meu RG é 12.345.678-9")
    assert "Avenida Central, 55" not in filtrar("Moro na Avenida Central, 55")
    assert "Beatriz" not in filtrar("Sou a Beatriz", {"nome_cliente": "Beatriz Lima"})
    with pytest.raises(AppError):
        filtrar("Minha senha é privada")
    assert "20 cm" in filtrar("Preciso de 20 cm")


def test_provedor_malformed_e_timeout_total(monkeypatch):
    """Verifica resposta inesperada e timeout total da integração.

    Args:
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    import asyncio
    import httpx
    from src.services import ia_service

    monkeypatch.setattr(ia_service.settings, "ai_enabled", True)
    monkeypatch.setattr(ia_service.settings, "ai_model", "teste")
    monkeypatch.setattr(ia_service.settings, "ai_api_key", "teste")
    monkeypatch.setattr(ia_service, "_url", lambda: "https://example.com")

    async def malformed(*a, **k):
        """Simula uma resposta HTTP com conteúdo inesperado.

        Args:
            a: Argumentos posicionais recebidos pela função simulada.
            k: Argumentos nomeados recebidos pela função simulada.
        """

        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.com"),
            json={"choices": [{"message": {"content": {}}}]},
        )

    monkeypatch.setattr(ia_service, "_post", malformed)
    with pytest.raises(AppError) as exc:
        ia_service.consultar_ia([])
    assert exc.value.status == 503

    async def slow(*a, **k):
        """Simula uma chamada que ultrapassa o tempo disponível.

        Args:
            a: Argumentos posicionais recebidos pela função simulada.
            k: Argumentos nomeados recebidos pela função simulada.
        """

        await asyncio.sleep(1)

    monkeypatch.setattr(ia_service, "_post", slow)
    monkeypatch.setattr(ia_service.settings, "ai_timeout_seconds", 0.01)
    monkeypatch.setattr(ia_service.settings, "ai_max_retries", 0)
    with pytest.raises(AppError) as exc:
        ia_service.consultar_ia([])
    assert exc.value.status == 503


def test_fluxo_completo_de_coleta_de_contato_sem_chamar_ia(monkeypatch):
    """Cria sessão, registra consentimento, valida contato e avança para conversa."""

    from src import routes
    from src.config.env import settings
    from src.repositories import chat_repository
    from src.services import chat_service
    from src.services.whatsapp_service import normalizar_telefone

    estado = {"etapa": "aviso_privacidade", "contato": None}
    chamadas_ia = []
    monkeypatch.setattr(settings, "chat_contact_stage", "before_ai")
    monkeypatch.setattr(routes, "limitar", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        chat_repository, "criar", lambda: ("sessao-teste", "token-teste")
    )

    def consentir(sid, token, aceito):
        assert (sid, token, aceito) == ("sessao-teste", "token-teste", True)
        estado["etapa"] = "coleta_dados"
        return estado["etapa"]

    def salvar_contato(sid, token, dados, editar=False):
        assert (sid, token, editar) == ("sessao-teste", "token-teste", False)
        if estado["etapa"] not in ("coleta_dados", "contato"):
            raise AppError("Etapa inv?lida.", 409, "ETAPA_INVALIDA")
        estado["contato"] = dados
        estado["etapa"] = "conversa"
        return estado["etapa"], 0

    monkeypatch.setattr(chat_repository, "consentir", consentir)
    monkeypatch.setattr(chat_repository, "salvar_contato", salvar_contato)
    monkeypatch.setattr(
        chat_service, "consultar_ia", lambda *args, **kwargs: chamadas_ia.append(args)
    )

    sessao = client.post("/api/chat/sessoes")
    assert sessao.status_code == 200, sessao.text
    dados_sessao = sessao.json()
    assert dados_sessao["etapa"] == "aviso_privacidade"
    sid = dados_sessao["sessao_id"]
    headers = {"X-Session-Token": dados_sessao["sessao_token"]}

    # The frontend contract requires accepting the privacy notice first.
    contato_antes_do_aceite = client.post(
        f"/api/chat/sessoes/{sid}/contato",
        headers=headers,
        json={"nome_cliente": "Maria Cliente", "telefone": "(11) 99999-1234"},
    )
    assert contato_antes_do_aceite.status_code == 409
    assert contato_antes_do_aceite.json()["erro"]["codigo"] == "ETAPA_INVALIDA"
    assert estado["etapa"] == "aviso_privacidade"
    assert estado["contato"] is None

    aceite = client.post(
        f"/api/chat/sessoes/{sid}/consentimento",
        headers=headers,
        json={"consentimento": True},
    )
    assert aceite.status_code == 200, aceite.text
    assert aceite.json()["etapa"] == "coleta_dados"

    invalido = client.post(
        f"/api/chat/sessoes/{sid}/contato",
        headers=headers,
        json={"nome_cliente": "Maria Cliente", "telefone": "11111111111"},
    )
    assert invalido.status_code == 422
    assert invalido.json()["erro"]["campos"] == ["telefone"]
    assert estado["contato"] is None

    contato = client.post(
        f"/api/chat/sessoes/{sid}/contato",
        headers=headers,
        json={"nome_cliente": "Maria Cliente", "telefone": "(11) 99999-1234"},
    )
    assert contato.status_code == 200, contato.text
    assert contato.json()["etapa"] == "conversa"
    assert estado["contato"]["nome_cliente"] == "Maria Cliente"
    assert estado["contato"]["telefone"] == "(11) 99999-1234"
    assert normalizar_telefone(estado["contato"]["telefone"]) == "5511999991234"
    assert chamadas_ia == []


from contextlib import contextmanager


@contextmanager
def _contexto_db_sem_uso():
    yield object()


def test_fluxo_after_ai_preserva_consentimento_e_exige_encaminhamento(monkeypatch):
    """After consent, conversation starts; contact POST is accepted after handoff."""
    from src import routes
    from src.config.env import settings
    from src.repositories import chat_repository

    state = {"etapa": "aviso_privacidade", "contato": None}
    monkeypatch.setattr(settings, "chat_contact_stage", "after_ai")
    monkeypatch.setattr(routes, "limitar", lambda *args, **kwargs: None)
    monkeypatch.setattr(chat_repository, "criar", lambda: ("after-ai-session", "secret"))

    def accept(sid, token, payload):
        assert payload is True
        state["etapa"] = "conversa"
        return state["etapa"]

    def handoff(sid, token):
        state["etapa"] = "contato"
        return 0

    def save_contact(sid, token, data, editar=False):
        if state["etapa"] != "contato":
            raise AppError("Etapa invalida.", 409, "ETAPA_INVALIDA")
        state["contato"] = data
        return state["etapa"], 0

    monkeypatch.setattr(chat_repository, "consentir", accept)
    monkeypatch.setattr(chat_repository, "encaminhar", handoff)
    monkeypatch.setattr(chat_repository, "salvar_contato", save_contact)

    session = client.post("/api/chat/sessoes").json()
    headers = {"X-Session-Token": session["sessao_token"]}
    accepted = client.post(
        f"/api/chat/sessoes/{session['sessao_id']}/consentimento",
        headers=headers,
        json={"consentimento": True},
    )
    assert accepted.status_code == 200
    assert accepted.json()["etapa"] == "conversa"
    rejected = client.post(
        f"/api/chat/sessoes/{session['sessao_id']}/contato",
        headers=headers,
        json={"nome_cliente": "Cliente Teste", "telefone": "31999990000"},
    )
    assert rejected.status_code == 409
    assert rejected.json()["erro"]["codigo"] == "ETAPA_INVALIDA"
    forwarded = client.post(
        f"/api/chat/sessoes/{session['sessao_id']}/encaminhar", headers=headers
    )
    assert forwarded.status_code == 200
    accepted_contact = client.post(
        f"/api/chat/sessoes/{session['sessao_id']}/contato",
        headers=headers,
        json={"nome_cliente": "Cliente Teste", "telefone": "31999990000"},
    )
    assert accepted_contact.status_code == 200
    assert accepted_contact.json()["etapa"] == "contato"
    assert state["contato"]["telefone"] == "31999990000"


def test_contato_recusa_etapa_coleta_sem_timestamp_de_consentimento(monkeypatch):
    from src.repositories import chat_repository

    monkeypatch.setattr(chat_repository.settings, "chat_contact_stage", "before_ai")
    monkeypatch.setattr(
        chat_repository,
        "_sessao",
        lambda conn, sid, token: {
            "etapa": "coleta_dados", "mensagens_count": 0,
            "processando": False, "consentimento_em": None,
        },
    )
    monkeypatch.setattr(chat_repository, "get_db", lambda: _contexto_db_sem_uso())
    with pytest.raises(AppError) as exc:
        chat_repository.salvar_contato(
            "id-ficticio", "token-ficticio",
            {"nome_cliente": "Cliente Teste", "telefone": "31999990000"},
        )
    assert exc.value.status == 409
    assert exc.value.codigo == "CONSENTIMENTO_OBRIGATORIO"


def test_contato_em_aviso_privacidade_mantem_409_e_registra_etapas_sem_pii(monkeypatch, caplog):
    """Logs the current and accepted stages without session credentials or contact data."""
    from src.repositories import chat_repository

    monkeypatch.setattr(chat_repository.settings, "chat_contact_stage", "before_ai")
    monkeypatch.setattr(
        chat_repository,
        "_sessao",
        lambda conn, sid, token: {
            "etapa": "aviso_privacidade",
            "mensagens_count": 0,
            "processando": False,
            "consentimento_em": "registered",
        },
    )
    monkeypatch.setattr(chat_repository, "get_db", lambda: _contexto_db_sem_uso())
    with pytest.raises(AppError) as exc:
        chat_repository.salvar_contato(
            "sessao-privada", "token-secreto",
            {"nome_cliente": "Cliente Privado", "telefone": "31999990000"},
        )
    assert exc.value.status == 409
    assert exc.value.codigo == "ETAPA_INVALIDA"
    assert "operation=registrar_contato" in caplog.text
    assert "current=aviso_privacidade" in caplog.text
    assert "expected=coleta_dados,contato" in caplog.text
    assert "Cliente Privado" not in caplog.text
    assert "31999990000" not in caplog.text
    assert "token-secreto" not in caplog.text
    assert "sessao-privada" not in caplog.text


def test_contato_com_coluna_ausente_retorna_erro_generico_e_loga_diagnostico(monkeypatch, caplog):
    """Sinaliza migration faltante sem devolver SQL nem dados pessoais."""

    from psycopg.errors import UndefinedColumn
    from src import routes
    from src.repositories import chat_repository

    monkeypatch.setattr(routes, "limitar", lambda *args, **kwargs: None)

    def schema_antigo(*args, **kwargs):
        raise UndefinedColumn("column processamento_expira_em does not exist")

    monkeypatch.setattr(chat_repository, "salvar_contato", schema_antigo)
    response = client.post(
        "/api/chat/sessoes/sessao-teste/contato",
        headers={"X-Session-Token": "token-teste"},
        json={"nome_cliente": "Maria Cliente", "telefone": "(11) 99999-1234"},
    )
    assert response.status_code == 500
    assert response.json()["erro"]["codigo"] == "ERRO_INTERNO"
    assert "processamento_expira_em" not in response.text
    assert "type=UndefinedColumn" in caplog.text
    assert "sqlstate=42703" in caplog.text
    assert "Maria Cliente" not in caplog.text
    assert "99999-1234" not in caplog.text
    assert "location=src/" in caplog.text


def test_http_exception_na_rota_contato_preserva_status_e_oculta_detalhe(monkeypatch):
    """Preserva status de HTTPException e não reflete seu detalhe interno."""

    from fastapi import HTTPException
    from src import routes
    from src.repositories import chat_repository

    monkeypatch.setattr(routes, "limitar", lambda *args, **kwargs: None)

    def contato_negado(*args, **kwargs):
        raise HTTPException(status_code=409, detail="telefone pessoal interno")

    monkeypatch.setattr(chat_repository, "salvar_contato", contato_negado)
    response = client.post(
        "/api/chat/sessoes/sessao-teste/contato",
        headers={"X-Session-Token": "token-teste"},
        json={"nome_cliente": "Maria Cliente", "telefone": "(11) 99999-1234"},
    )
    assert response.status_code == 409
    assert response.json()["erro"]["codigo"] == "HTTP_409"
    assert "telefone pessoal interno" not in response.text


def test_contato_invalido_gera_422():
    """Confere o erro de validação ao receber telefone inválido."""

    response = client.post(
        "/api/chat/sessoes/teste/contato",
        json={"nome_cliente": "Cliente teste", "telefone": "11111111111"},
    )
    assert response.status_code == 422
    assert response.json() == {
        "erro": {
            "codigo": "VALIDACAO_INVALIDA",
            "mensagem": "Dados da requisição inválidos.",
            "campos": ["telefone"],
        }
    }


def test_cors_em_respostas_413_e_500(monkeypatch):
    from fastapi.middleware.cors import CORSMiddleware

    origem = "http://localhost:5500"
    cors = next(
        middleware
        for middleware in app.user_middleware
        if middleware.cls is CORSMiddleware
    )
    monkeypatch.setitem(cors.kwargs, "allow_origins", [origem])
    monkeypatch.setattr(app, "middleware_stack", None)

    def falhar(*args):
        raise RuntimeError("Detalhe privado")

    monkeypatch.setattr(catalogo_routes.catalogo, "produtos", falhar)
    headers = {"Origin": origem}
    grande = client.post("/api/auth/login", headers=headers, content=b"x" * 32769)
    erro = client.get("/api/catalogo/produtos", headers=headers)
    assert grande.status_code == 413
    assert erro.status_code == 500
    assert erro.json()["erro"]["codigo"] == "ERRO_INTERNO"
    assert "Detalhe privado" not in erro.text
    for resposta in (grande, erro):
        assert resposta.headers["access-control-allow-origin"] == origem
        assert resposta.headers["cache-control"] == "no-store"


def test_log_postgres_sanitiza_mensagem_primaria_e_inclui_diag(caplog):
    """Logs PostgreSQL schema metadata but redacts personal and secret values."""
    from types import SimpleNamespace
    from src.middlewares.erros import registrar_erro_postgres

    erro = SimpleNamespace(
        sqlstate="42703",
        __traceback__=None,
        diag=SimpleNamespace(
            column_name="processamento_expira_em",
            table_name="sessoes_chat",
            message_primary=(
                'invalid value "Ana Cliente (11) 99999-1234" for ana@example.com '
                'token=secret-value'
            ),
        ),
    )
    registrar_erro_postgres(erro)

    assert "sqlstate=42703" in caplog.text
    assert "column=processamento_expira_em" in caplog.text
    assert "table=sessoes_chat" in caplog.text
    assert "primary=database error (message redacted)" in caplog.text
    assert "Ana Cliente" not in caplog.text
    assert "99999-1234" not in caplog.text
    assert "ana@example.com" not in caplog.text
    assert "secret-value" not in caplog.text


def test_edicao_produto_preserva_links_inativos_e_remove_somente_explicitos():
    from src.repositories.admin_repository import _links

    class Cursor:
        def __init__(self, rows=None):
            self.rows = rows or []
        def fetchall(self):
            return self.rows
        def fetchone(self):
            return {"n": 0}

    class Connection:
        def __init__(self):
            self.calls = []
        def execute(self, sql, params=()):
            self.calls.append((sql, params))
            if sql.startswith("SELECT aplicacao_id"):
                return Cursor([{"aplicacao_id": 9}])
            return Cursor()

    conn = Connection()
    _links(conn, 3, [9])
    assert not any(sql.startswith("DELETE") for sql, _ in conn.calls)
    assert not any(sql.startswith("INSERT") for sql, _ in conn.calls)

    conn = Connection()
    _links(conn, 3, [], [9])
    deletes = [(sql, params) for sql, params in conn.calls if sql.startswith("DELETE")]
    assert len(deletes) == 1
    assert deletes[0][1] == (3, [9])


def test_catalogo_publico_filtra_aplicacao_inativa_e_admin_a_exibe(monkeypatch):
    from src.repositories import catalogo_repository

    queries = []
    monkeypatch.setattr(
        catalogo_repository,
        "_buscar",
        lambda sql, args=(): queries.append(sql) or [],
    )
    catalogo_repository.listar_produtos()
    catalogo_repository.listar_produtos(
        include_hidden=True, include_inactive_applications=True
    )
    assert "AND a.ativo" in queries[0]
    assert "'ativo',a.ativo" in queries[1]
    assert "WHERE pa.produto_id=p.id)" in queries[1]


def test_admin_equipe_exige_admin_e_repo_retorna_apenas_id_nome(monkeypatch):
    from src.middlewares.autenticar import usuario_atual
    from src.repositories import usuarios_repository

    class Cursor:
        def fetchall(self):
            return [{"id": 8, "nome": "Equipe Teste"}]
    class Connection:
        def __init__(self): self.query = ""
        def execute(self, sql, params=()):
            self.query = sql
            return Cursor()
        def __enter__(self): return self
        def __exit__(self, *args): return False

    conn = Connection()
    monkeypatch.setattr(usuarios_repository, "get_db", lambda: conn)
    equipe = usuarios_repository.listar_equipe()
    assert equipe == [{"id": 8, "nome": "Equipe Teste"}]
    assert "perfil='funcionario'" in conn.query and "WHERE ativo" in conn.query
    assert "senha_hash" not in conn.query and "email" not in conn.query

    monkeypatch.setattr("src.routes.admin.equipe", lambda: equipe)
    app.dependency_overrides[usuario_atual] = lambda: {"id": 8, "perfil": "funcionario"}
    try:
        assert client.get("/api/admin/equipe").status_code == 403
        app.dependency_overrides[usuario_atual] = lambda: {"id": 1, "perfil": "admin"}
        response = client.get("/api/admin/equipe")
        assert response.status_code == 200
        assert response.json() == [{"id": 8, "nome": "Equipe Teste"}]
        assert "email" not in response.text and "senha_hash" not in response.text
    finally:
        app.dependency_overrides.clear()


def test_patch_sob_medida_distingue_omitido_de_null_e_restringe_atribuicao(monkeypatch):
    from src.middlewares.autenticar import usuario_atual
    from src.controllers import solicitacoes_controller

    received = []
    monkeypatch.setattr(
        solicitacoes_controller.repo,
        "atualizar",
        lambda sid, data: received.append((sid, data)) or data,
    )
    app.dependency_overrides[usuario_atual] = lambda: {"id": 4, "perfil": "funcionario"}
    try:
        omitted = client.patch(
            "/api/solicitacoes/25", json={"status": "em_atendimento"}
        )
        explicit_null = client.patch("/api/solicitacoes/25", json={"sob_medida": None})
        denied = client.patch(
            "/api/solicitacoes/25", json={"responsavel_id": 7}
        )
        assert omitted.status_code == 200 and "sob_medida" not in omitted.json()
        assert explicit_null.status_code == 200 and explicit_null.json() == {"sob_medida": None}
        assert denied.status_code == 403
        assert received == [
            (25, {"status": "em_atendimento"}),
            (25, {"sob_medida": None}),
        ]
    finally:
        app.dependency_overrides.clear()


def test_detalhe_solicitacao_inclui_nome_responsavel_sem_dados_internos(monkeypatch):
    from src.repositories import solicitacoes_repository

    solicitacao = {
        "id": 25, "nome_cliente": "Cliente Teste", "telefone": "31999990000",
        "email": None, "consentimento_dados": True, "consentimento_em": None,
        "aviso_privacidade_versao": "1.0", "status": "em_atendimento",
        "sob_medida": None, "responsavel_id": 7, "responsavel_nome": "Pessoa da Equipe",
        "relatorio": None, "relatorio_resumo": None, "relatorio_ia": None,
    }
    queries = []
    class Cursor:
        def __init__(self, row=None, rows=None): self.row, self.rows = row, rows or []
        def fetchone(self): return self.row
        def fetchall(self): return self.rows
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, sql, params=()):
            queries.append(sql)
            return Cursor(dict(solicitacao)) if len(queries) == 1 else Cursor(rows=[])
    monkeypatch.setattr(solicitacoes_repository, "get_db", Connection)
    item = solicitacoes_repository.obter(25)
    assert item["atendimento"] == {
        "sob_medida": None,
        "responsavel_id": 7,
        "responsavel_nome": "Pessoa da Equipe",
    }
    assert "responsavel_nome" not in item
    assert "u.nome AS responsavel_nome" in queries[0]
    assert "senha_hash" not in queries[0] and "u.email" not in queries[0]


def test_logs_postgres_incluem_id_requisicao_e_rota_sem_dados_pessoais(caplog):
    from types import SimpleNamespace
    from src.middlewares.erros import registrar_erro_postgres

    erro = SimpleNamespace(
        sqlstate="42703", __traceback__=None,
        diag=SimpleNamespace(column_name="processamento_id", table_name="sessoes_chat", message_primary="column x does not exist"),
    )
    request = SimpleNamespace(
        state=SimpleNamespace(request_id="request-id-ficticio"),
        scope={"route": SimpleNamespace(path="/api/chat/sessoes/{sid}/contato")},
    )
    registrar_erro_postgres(erro, request)
    assert "request_id=request-id-ficticio" in caplog.text
    assert "route=/api/chat/sessoes/{sid}/contato" in caplog.text
    assert "sqlstate=42703" in caplog.text


def test_repository_contact_transition_for_both_modes(monkeypatch):
    from src.repositories import chat_repository

    class Connection:
        def __init__(self): self.updates = []
        def execute(self, sql, params=()): self.updates.append((sql, params))
    class Context:
        def __init__(self, conn): self.conn = conn
        def __enter__(self): return self.conn
        def __exit__(self, *args): return False

    conn = Connection()
    monkeypatch.setattr(chat_repository, "get_db", lambda: Context(conn))
    monkeypatch.setattr(chat_repository, "_sessao", lambda *args: {
        "etapa": "coleta_dados", "mensagens_count": 0,
        "processando": False, "consentimento_em": "accepted",
    })
    monkeypatch.setattr(chat_repository.settings, "chat_contact_stage", "before_ai")
    stage, count = chat_repository.salvar_contato(
        "session", "token", {"nome_cliente": "Cliente", "telefone": "31999990000"}
    )
    assert (stage, count) == ("conversa", 0)
    assert "etapa=%s" in conn.updates[-1][0]
    assert conn.updates[-1][1][1] == "conversa"

    monkeypatch.setattr(chat_repository.settings, "chat_contact_stage", "after_ai")
    monkeypatch.setattr(chat_repository, "_sessao", lambda *args: {
        "etapa": "conversa", "mensagens_count": 1,
        "processando": False, "consentimento_em": "accepted",
    })
    with pytest.raises(AppError) as exc:
        chat_repository.salvar_contato(
            "session", "token", {"nome_cliente": "Cliente", "telefone": "31999990000"}
        )
    assert exc.value.codigo == "ETAPA_INVALIDA"

    monkeypatch.setattr(chat_repository, "_sessao", lambda *args: {
        "etapa": "contato", "mensagens_count": 1,
        "processando": False, "consentimento_em": "accepted",
    })
    stage, count = chat_repository.salvar_contato(
        "session", "token", {"nome_cliente": "Cliente", "telefone": "31999990000"}
    )
    assert (stage, count) == ("contato", 1)


def test_repository_atribuicao_rejeita_admin_inativo_ou_inexistente(monkeypatch):
    from src.repositories import solicitacoes_repository

    queries = []
    class Cursor:
        def fetchone(self): return None
    class Connection:
        def execute(self, sql, params=()):
            queries.append(sql)
            return Cursor()
        def __enter__(self): return self
        def __exit__(self, *args): return False
    monkeypatch.setattr(solicitacoes_repository, "get_db", Connection)
    with pytest.raises(AppError) as exc:
        solicitacoes_repository.atualizar(25, {"responsavel_id": 9})
    assert exc.value.codigo == "RESPONSAVEL_INVALIDO"
    assert "ativo AND perfil='funcionario'" in queries[0]
