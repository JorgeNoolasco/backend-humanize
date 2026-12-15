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
    }
    assert expected.issubset(app.openapi()["paths"])
    assert "put" in app.openapi()["paths"]["/api/chat/sessoes/{sid}/contato"]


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
