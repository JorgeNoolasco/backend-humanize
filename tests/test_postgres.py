"""Testes isolados: exigem banco exclusivo de teste, nunca de produção."""

import os
from pathlib import Path
from uuid import uuid4
import pytest
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


@pytest.fixture
def banco():
    """Cria um schema temporário em banco de teste e o remove ao final.

    Yields:
        Conexão com o schema criado exclusivamente para o teste.
    """

    url = os.getenv("TEST_DATABASE_URL")
    if not url or os.getenv("HUMANIZE_TEST_DATABASE") != "1":
        pytest.skip("Banco de teste não configurado")
    if not conninfo_to_dict(url).get("dbname", "").endswith("_test"):
        pytest.fail(
            "TEST_DATABASE_URL deve usar banco exclusivo cujo nome termine em _test"
        )
    schema = "humanize_test_" + uuid4().hex
    with psycopg.connect(url, autocommit=True, row_factory=dict_row) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            conn.execute(
                sql.SQL("SET search_path TO {}").format(sql.Identifier(schema))
            )
            conn.execute(
                "CREATE TABLE schema_migrations (version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
            )
            conn.execute(Path("database/schema.sql").read_text(encoding="utf-8"))
            for migration in sorted(Path("database/migrations").glob("*.sql")):
                conn.execute(migration.read_text(encoding="utf-8"))
            yield conn
        finally:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )


def test_dict_row_jsonb_integridade(banco):
    """Verifica dicionários, JSONB e chave estrangeira no PostgreSQL.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
    """

    cat = banco.execute(
        "INSERT INTO categorias(nome,slug) VALUES ('Teste','teste') RETURNING id"
    ).fetchone()
    item = banco.execute(
        "INSERT INTO produtos(categoria_id,slug,nome,especificacoes) VALUES (%s,%s,%s,%s) RETURNING especificacoes",
        (cat["id"], "item", "Item", Jsonb({"medida": [10, 20]})),
    ).fetchone()
    assert isinstance(item, dict) and item["especificacoes"] == {"medida": [10, 20]}
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        banco.execute(
            "INSERT INTO produtos(categoria_id,slug,nome) VALUES (999999,'invalido','Inválido')"
        )


def test_rollback_solicitacao_relatorio(banco):
    """Confere o rollback conjunto de solicitação e relatório.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
    """

    with pytest.raises(RuntimeError):
        with banco.transaction():
            row = banco.execute(
                "INSERT INTO solicitacoes(nome_cliente,telefone,mensagem_inicial,consentimento_dados) VALUES ('Teste','11999999999','Teste',true) RETURNING id"
            ).fetchone()
            banco.execute(
                "INSERT INTO relatorios(solicitacao_id,resumo,dados_triagem) VALUES (%s,%s,%s)",
                (row["id"], "Teste", Jsonb({"necessidade": "Teste"})),
            )
            raise RuntimeError("força rollback")
    assert banco.execute("SELECT count(*) AS n FROM solicitacoes").fetchone()["n"] == 0
    assert banco.execute("SELECT count(*) AS n FROM relatorios").fetchone()["n"] == 0


def test_fluxo_painel_com_postgres_e_ia_simulada(banco, monkeypatch):
    """Exercita sessão, IA simulada e painel usando PostgreSQL isolado.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    import json
    from psycopg.conninfo import make_conninfo
    from fastapi.testclient import TestClient
    from src.app import app
    from src.config.env import settings
    from src.services import ia_service
    from src.utils.security import gerar_hash_senha
    from psycopg.types.json import Jsonb

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    url = make_conninfo(
        os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
    )
    monkeypatch.setattr(settings, "database_url", url)
    monkeypatch.setattr(
        settings, "jwt_secret", "isolated-test-secret-with-more-than-32-chars"
    )
    monkeypatch.setattr(settings, "chat_contact_stage", "before_ai")
    monkeypatch.setattr(settings, "ai_enabled", True)
    monkeypatch.setattr(settings, "ai_api_key", "fake-key")
    monkeypatch.setattr(settings, "ai_model", "fake-model")
    monkeypatch.setattr(settings, "ai_provider", "openai_compatible")
    monkeypatch.setattr(
        ia_service, "_url", lambda: "https://example.com/chat/completions"
    )
    cat = banco.execute(
        "INSERT INTO categorias(nome,slug) VALUES ('Categoria teste','categoria-teste') RETURNING id"
    ).fetchone()["id"]
    banco.execute(
        "INSERT INTO aplicacoes(nome,slug) VALUES ('Drenagem teste','drenagem-teste')"
    )
    for slug, name, active in [
        ("produto-a", "Produto A", True),
        ("produto-b", "Produto B", True),
        ("oculto", "Oculto", False),
    ]:
        banco.execute(
            "INSERT INTO produtos(categoria_id,slug,nome,ativo,imagem_url) VALUES (%s,%s,%s,%s,%s)",
            (cat, slug, name, active, "https://example.org/" + slug + ".jpg"),
        )
    banco.execute(
        "UPDATE produtos SET imagem_url=NULL, fotos=%s WHERE slug='produto-b'",
        (Jsonb([{"url": "https://example.org/produto-b.jpg"}]),),
    )
    banco.execute(
        "INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES (%s,%s,%s,%s)",
        (
            "Atendente",
            "atendente@example.org",
            gerar_hash_senha("senha-de-teste-comprida"),
            "funcionario",
        ),
    )
    capturas = []

    async def provider(url, headers, body, timeout):
        """Captura o payload e devolve uma triagem fictícia ao teste.

        Args:
            url: URL de destino da requisição HTTP.
            headers: Cabeçalhos HTTP enviados ao provedor.
            body: Corpo JSON enviado ao provedor.
            timeout: Limite de tempo configurado para a requisição.
        """

        import httpx

        capturas.append(body)
        content = {
            "resposta": "Qual a profundidade?",
            "triagem": {
                **ia_service.Triagem().model_dump(),
                "resumo": "Ana Cliente precisa de drenagem, telefone (31) 99999-0014",
                "necessidade": "Drenagem",
                "aplicacao": "drenagem-teste",
                "produto_slugs": [
                    "produto-a",
                    "produto-b",
                    "produto-a",
                ],
                "medidas_informadas": "40 cm",
                "local": "rua do condomínio",
                "circulacao": "veiculos",
                "informacoes_pendentes": ["Profundidade", "Quantidade"],
                "encaminhar_funcionario": True,
            },
        }
        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.com"),
            json={"choices": [{"message": {"content": json.dumps(content)}}]},
        )

    banco.execute("""INSERT INTO produto_aplicacoes(produto_id,aplicacao_id)
        SELECT p.id,a.id FROM produtos p CROSS JOIN aplicacoes a WHERE p.ativo""")
    monkeypatch.setattr(ia_service, "_post", provider)
    client = TestClient(app, raise_server_exceptions=True)
    session = client.post("/api/chat/sessoes").json()
    sid, token = session["sessao_id"], session["sessao_token"]
    hdr = {"X-Session-Token": token}
    assert session["etapa"] == "aviso_privacidade"
    consentimento = client.post(
        f"/api/chat/sessoes/{sid}/consentimento",
        headers=hdr,
        json={"consentimento": True},
    )
    assert consentimento.status_code == 200, consentimento.text
    assert consentimento.json()["etapa"] == "coleta_dados"
    dados = {
        "nome_cliente": "Ana Cliente",
        "telefone": "(31) 99999-0014",
        "email": "ana@example.org",
    }
    resposta_contato = client.post(
        f"/api/chat/sessoes/{sid}/contato", headers=hdr, json=dados
    )
    assert resposta_contato.status_code == 200, resposta_contato.text
    assert resposta_contato.json()["etapa"] == "conversa"
    salvo = banco.execute(
        "SELECT etapa,dados_contato FROM sessoes_chat WHERE id=%s", (sid,)
    ).fetchone()
    assert salvo["etapa"] == "conversa"
    assert salvo["dados_contato"]["nome_cliente"] == dados["nome_cliente"]
    assert salvo["dados_contato"]["telefone"] == dados["telefone"]
    banco.execute(
        "UPDATE sessoes_chat SET expira_em=now()+interval '1 minute' WHERE id=%s",
        (sid,),
    )
    response = client.post(
        f"/api/chat/sessoes/{sid}/mensagens",
        headers=hdr,
        json={
            "mensagem": "Ana Cliente, ana@example.org, (31) 99999-0014: drenagem 40 cm"
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["triagem"]["local"] == "rua do condomínio"
    assert banco.execute(
        "SELECT expira_em > now()+interval '29 minutes' AS renovada FROM sessoes_chat WHERE id=%s",
        (sid,),
    ).fetchone()["renovada"]
    assert response.json()["triagem"]["produto_slugs"] == ["produto-a", "produto-b"]
    corpo = json.dumps(capturas, ensure_ascii=False)
    assert all(p not in corpo for p in ("Ana Cliente", "ana@example.org", "99999-0014"))
    assert "40 cm" in corpo
    assert (
        client.post(f"/api/chat/sessoes/{sid}/encaminhar", headers=hdr).json()["etapa"]
        == "contato"
    )
    # Simula uma triagem antiga contaminada após a primeira filtragem: a escrita deve validar novamente.
    banco.execute(
        "UPDATE sessoes_chat SET triagem=jsonb_set(triagem,'{resumo}',%s::jsonb) WHERE id=%s",
        (Jsonb("Ana Cliente usa (31) 99999-0014 para drenagem"), sid),
    )
    divergente = {
        "nome_cliente": "Outra Pessoa",
        "sessao_id": sid,
        "sessao_token": token,
    }
    assert (
        client.post(
            "/api/solicitacoes",
            json=divergente,
            headers={"Idempotency-Key": "chave-divergente-123456"},
        ).status_code
        == 409
    )
    request_data = {
        "sessao_id": sid,
        "sessao_token": token,
    }
    result = client.post(
        "/api/solicitacoes",
        json=request_data,
        headers={"Idempotency-Key": "unique-test-key-123456"},
    )
    assert result.status_code == 200, result.text
    solicitacao_id = result.json()["id"]
    assert (
        client.post(
            "/api/solicitacoes",
            json=request_data,
            headers={"Idempotency-Key": "unique-test-key-123456"},
        ).json()["id"]
        == solicitacao_id
    )
    assert (
        banco.execute("SELECT 1 FROM sessoes_chat WHERE id=%s", (sid,)).fetchone()
        is None
    )
    login = client.post(
        "/api/auth/login",
        json={"email": "atendente@example.org", "senha": "senha-de-teste-comprida"},
    )
    assert login.status_code == 200, login.text
    auth = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert client.get("/api/solicitacoes/contagem").status_code == 401
    assert client.get(f"/api/solicitacoes/{solicitacao_id}").status_code == 401
    counts = client.get("/api/solicitacoes/contagem", headers=auth)
    assert (
        counts.status_code == 200
        and counts.json()["novas"] == 1
        and counts.json()["total"] == 1
    )
    detail = client.get(f"/api/solicitacoes/{solicitacao_id}", headers=auth)
    assert detail.status_code == 200, detail.text
    item = detail.json()
    report = item["relatorio"]
    assert report["aplicacao"] == {"slug": "drenagem-teste", "nome": "Drenagem teste"}
    assert [p["slug"] for p in report["produtos_interesse"]] == [
        "produto-a",
        "produto-b",
    ]
    assert all(
        p["id"] and p["imagem_url"].startswith("https://example.org/")
        for p in report["produtos_interesse"]
    )
    assert (
        report["informacoes_pendentes"] == ["Profundidade", "Quantidade"]
        and report["requer_validacao_humana"]
        and report["gerado_por_ia"] is True
    )
    assert (
        "Ana Cliente" not in report["resumo"] and "99999-0014" not in report["resumo"]
    )
    assert item["contato"]["link_whatsapp"] == "https://wa.me/5531999990014"
    assert item["contato"]["consentimento_dados"] is True
    assert item["contato"]["consentimento_em"] is not None
    assert item["contato"]["versao_aviso_privacidade"] == "1.0"
    assert item["atendimento"]["sob_medida"] is None
    updated = client.patch(
        f"/api/solicitacoes/{solicitacao_id}",
        headers=auth,
        json={"status": "em_atendimento", "sob_medida": True},
    )
    assert (
        updated.status_code == 200
        and updated.json()["atendimento"]["sob_medida"] is True
    )
    assert (
        client.get("/api/solicitacoes/contagem", headers=auth).json()["em_atendimento"]
        == 1
    )
    listing = client.get("/api/solicitacoes", headers=auth).json()
    assert "telefone" not in listing[0] and "email" not in listing[0]
    assert listing[0]["sob_medida"] is True
    banco.execute("UPDATE produtos SET ativo=false WHERE slug='produto-b'")
    assert (
        len(
            client.get(f"/api/solicitacoes/{solicitacao_id}", headers=auth).json()[
                "relatorio"
            ]["produtos_interesse"]
        )
        == 2
    )
    assert banco.execute("SELECT count(*) AS n FROM mensagens").fetchone()["n"] == 0


def test_rls_habilitada_e_retrocompatibilidade(banco):
    """Verifica RLS e migração idempotente de produto legado.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
    """

    rows = banco.execute(
        """SELECT c.relname,c.relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=current_schema() AND c.relname=ANY(%s)""",
        (
            [
                "usuarios",
                "solicitacoes",
                "relatorios",
                "sessoes_chat",
                "solicitacao_produtos",
                "rate_limits",
            ],
        ),
    ).fetchall()
    assert len(rows) == 6 and all(row["relrowsecurity"] for row in rows)
    cat = banco.execute(
        "INSERT INTO categorias(nome,slug) VALUES ('Teste','teste') RETURNING id"
    ).fetchone()["id"]
    banco.execute(
        "INSERT INTO produtos(categoria_id,nome,slug,ativo) VALUES (%s,'Produto antigo','antigo',false)",
        (cat,),
    )
    sid = banco.execute(
        "INSERT INTO solicitacoes(nome_cliente,telefone,mensagem_inicial,consentimento_dados) VALUES ('Pessoa teste','11999999999','Teste',true) RETURNING id"
    ).fetchone()["id"]
    banco.execute(
        "INSERT INTO relatorios(solicitacao_id,resumo,dados_triagem) VALUES (%s,%s,%s)",
        (sid, "legado", Jsonb({"produto_slug": "antigo"})),
    )
    banco.execute(
        Path("database/migrations/002_solicitacao_produtos.sql").read_text(
            encoding="utf-8"
        )
    )
    banco.execute(
        Path("database/migrations/002_solicitacao_produtos.sql").read_text(
            encoding="utf-8"
        )
    )
    assert (
        banco.execute(
            "SELECT count(*) AS n FROM solicitacao_produtos WHERE solicitacao_id=%s",
            (sid,),
        ).fetchone()["n"]
        == 1
    )
    assert (
        banco.execute(
            "SELECT gerado_por_ia FROM relatorios WHERE solicitacao_id=%s", (sid,)
        ).fetchone()["gerado_por_ia"]
        is None
    )


def test_triagem_invalida_nao_cria_solicitacao(banco, monkeypatch):
    """Confirma que triagem inválida impede gravação da solicitação.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    from datetime import datetime, timedelta, timezone
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from src.repositories.solicitacoes_repository import criar
    from src.utils.app_error import AppError
    import hashlib

    sid = str(uuid4())
    token = "token-seguro-de-teste-1234"
    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    banco.execute(
        "INSERT INTO sessoes_chat(id,token_hash,etapa,triagem,dados_contato,consentimento_em,aviso_versao,expira_em) VALUES (%s,%s,'contato',%s,%s,now(),'1.0',%s)",
        (
            sid,
            hashlib.sha256(token.encode()).hexdigest(),
            Jsonb({"informacoes_pendentes": "não é lista"}),
            Jsonb(
                {
                    "nome_cliente": "Ana Cliente",
                    "telefone": "11999999999",
                    "email": None,
                }
            ),
            datetime.now(timezone.utc) + timedelta(minutes=5),
        ),
    )
    with pytest.raises(AppError) as error:
        criar(
            {
                "nome_cliente": "Ana Cliente",
                "telefone": "11999999999",
                "email": None,
                "consentimento_dados": True,
                "sessao_id": sid,
                "sessao_token": token,
            },
            "chave-unica-de-teste",
        )
    assert error.value.codigo == "TRIAGEM_INVALIDA"
    assert banco.execute("SELECT count(*) AS n FROM solicitacoes").fetchone()["n"] == 0
    assert banco.execute("SELECT 1 FROM sessoes_chat WHERE id=%s", (sid,)).fetchone()


def test_relatorio_sem_resumo_nao_usa_mensagem_pessoal(banco, monkeypatch):
    """Evita que mensagem pessoal preencha o resumo técnico ausente.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    from datetime import datetime, timedelta, timezone
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from src.repositories.solicitacoes_repository import criar
    import hashlib

    sid = str(uuid4())
    token = "token-seguro-de-teste-1234"
    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    banco.execute(
        "INSERT INTO sessoes_chat(id,token_hash,etapa,triagem,dados_contato,consentimento_em,aviso_versao,expira_em) VALUES (%s,%s,'contato',%s,%s,now(),'1.0',%s)",
        (
            sid,
            hashlib.sha256(token.encode()).hexdigest(),
            Jsonb({"necessidade": "Obra"}),
            Jsonb(
                {
                    "nome_cliente": "Ana Cliente",
                    "telefone": "11999999999",
                    "email": None,
                }
            ),
            datetime.now(timezone.utc) + timedelta(minutes=5),
        ),
    )
    criado = criar(
        {
            "nome_cliente": "Ana Cliente",
            "telefone": "11999999999",
            "email": None,
            "mensagem_inicial": "Meu nome é Ana Cliente",
            "consentimento_dados": True,
            "sessao_id": sid,
            "sessao_token": token,
        },
        "chave-unica-de-teste",
    )
    report = banco.execute(
        "SELECT resumo,dados_triagem FROM relatorios WHERE solicitacao_id=%s",
        (criado["id"],),
    ).fetchone()
    assert "Ana Cliente" not in str(report)
    assert report["resumo"].startswith("Resumo não disponível")


def test_reserva_concorrencia_idempotencia_e_oito(banco, monkeypatch):
    """Testa concorrência, reenvio idempotente e limite de mensagens.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    import hashlib
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timedelta, timezone
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from src.services import chat_service
    from src.validators.chat_validator import Mensagem
    from src.utils.app_error import AppError

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    sid = str(uuid4())
    token = "token-para-chat-123456789"
    banco.execute(
        "INSERT INTO sessoes_chat(id,token_hash,etapa,expira_em,consentimento_em,dados_contato) VALUES (%s,%s,'conversa',%s,now(),%s)",
        (
            sid,
            hashlib.sha256(token.encode()).hexdigest(),
            datetime.now(timezone.utc) + timedelta(minutes=20),
            Jsonb({"nome_cliente": "Ana Cliente", "telefone": "11999999999"}),
        ),
    )
    started = threading.Event()
    release = threading.Event()
    calls = []
    monkeypatch.setattr(chat_service, "montar_prompt", lambda *a: [])

    def provedor(messages, **kwargs):
        """Bloqueia temporariamente e devolve uma resposta fictícia ao teste.

        Args:
            messages: Mensagens recebidas pelo provedor simulado.
        """

        calls.append(1)
        started.set()
        assert release.wait(5)
        return {
            "resposta": "Qual medida?",
            "triagem": {
                "necessidade": "Drenagem",
                "informacoes_pendentes": ["Medidas"],
            },
        }

    monkeypatch.setattr(chat_service, "consultar_ia", provedor)
    payload = Mensagem(mensagem="Preciso de drenagem 50 cm")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(
            chat_service.mensagem, sid, token, payload, "chave-idempotente-0001"
        )
        assert started.wait(5)
        # O lock precisa estar livre enquanto o provedor está bloqueado.
        with banco.transaction():
            banco.execute(
                "SELECT id FROM sessoes_chat WHERE id=%s FOR UPDATE NOWAIT", (sid,)
            ).fetchone()
        with pytest.raises(AppError) as exc:
            chat_service.mensagem(sid, token, payload, "outra-chave-00000000")
        assert exc.value.status == 409
        release.set()
        first = future.result(timeout=5)
    assert chat_service.mensagem(sid, token, payload, "chave-idempotente-0001") == first
    assert len(calls) == 1
    with pytest.raises(AppError) as exc:
        chat_service.mensagem(
            sid, token, Mensagem(mensagem="Outro texto"), "chave-idempotente-0001"
        )
    assert exc.value.codigo == "IDEMPOTENCIA_CONFLITO"
    for i in range(7):
        result = chat_service.mensagem(sid, token, payload, "outra-chave-%08d" % i)
    assert result["etapa"] == "analise" and result["mensagens_restantes"] == 0
    assert (
        banco.execute(
            "SELECT mensagens_count FROM sessoes_chat WHERE id=%s", (sid,)
        ).fetchone()["mensagens_count"]
        == 8
    )
    with pytest.raises(AppError):
        chat_service.mensagem(sid, token, payload, "nona-chave-0000000")


def test_reserva_expirada_e_resposta_atrasada(banco, monkeypatch):
    """Impede que uma operação expirada substitua o resultado recuperado.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    import hashlib
    from datetime import datetime, timedelta, timezone
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from src.repositories import chat_repository
    from src.services import chat_service
    from src.validators.chat_validator import Mensagem
    from src.utils.app_error import AppError

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    sid = str(uuid4())
    token = "token-para-chat-123456789"
    payload = Mensagem(mensagem="Drenagem 50 cm")
    banco.execute(
        "INSERT INTO sessoes_chat(id,token_hash,etapa,expira_em,consentimento_em,dados_contato) VALUES (%s,%s,'conversa',%s,now(),%s)",
        (
            sid,
            hashlib.sha256(token.encode()).hexdigest(),
            datetime.now(timezone.utc) + timedelta(minutes=20),
            Jsonb({"nome_cliente": "Ana Cliente", "telefone": "11999999999"}),
        ),
    )
    _, operacao, chave_hash, _ = chat_repository.reservar(
        sid, token, "chave-repetida-123456", payload.mensagem
    )
    banco.execute(
        "UPDATE sessoes_chat SET processamento_expira_em=now()-interval '1 second' WHERE id=%s",
        (sid,),
    )
    monkeypatch.setattr(chat_service, "montar_prompt", lambda *a: [])
    monkeypatch.setattr(
        chat_service,
        "consultar_ia",
        lambda p, **kw: {
            "resposta": "Obrigado",
            "triagem": {"necessidade": "Drenagem"},
        },
    )
    result = chat_service.mensagem(sid, token, payload, "chave-repetida-123456")
    assert result["mensagens_restantes"] == 7
    with pytest.raises(AppError):
        chat_repository.finalizar(
            sid, token, operacao, chave_hash, lambda conn, s: None
        )
    assert (
        banco.execute(
            "SELECT mensagens_count FROM sessoes_chat WHERE id=%s", (sid,)
        ).fetchone()["mensagens_count"]
        == 1
    )


def test_limpeza_e_rate_limit_login(banco, monkeypatch):
    """Exercita a limpeza protegida e o limite de tentativas de login.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
    """

    from datetime import datetime, timedelta, timezone
    from psycopg.conninfo import make_conninfo
    from fastapi.testclient import TestClient
    from src.app import app
    from src.config.env import settings

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    monkeypatch.setattr(settings, "cron_secret", "segredo-cron-de-teste")
    monkeypatch.setattr(settings, "login_rate_limit_per_hour", 1)
    sid = str(uuid4())
    banco.execute(
        "INSERT INTO sessoes_chat(id,token_hash,etapa,expira_em,dados_contato) VALUES (%s,'hash','conversa',%s,%s)",
        (
            sid,
            datetime.now(timezone.utc) - timedelta(seconds=1),
            Jsonb({"nome_cliente": "Teste"}),
        ),
    )
    banco.execute(
        "INSERT INTO rate_limits(chave,janela,total) VALUES('expirado',now()-interval '3 hours',1)"
    )
    client = TestClient(app)
    assert client.get("/api/internal/limpar-sessoes").status_code == 404
    assert (
        client.get(
            "/api/internal/limpar-sessoes",
            headers={"Authorization": "Bearer segredo-cron-de-teste"},
        ).status_code
        == 200
    )
    assert (
        banco.execute("SELECT 1 FROM sessoes_chat WHERE id=%s", (sid,)).fetchone()
        is None
    )
    assert (
        banco.execute("SELECT 1 FROM rate_limits WHERE chave='expirado'").fetchone()
        is None
    )
    credentials = {"email": "ninguem@example.org", "senha": "senha-invalida"}
    assert client.post("/api/auth/login", json=credentials).status_code == 401
    assert client.post("/api/auth/login", json=credentials).status_code == 429


def test_permissoes_papel_dedicado(banco):
    """Confere os privilégios e políticas do papel SQL dedicado.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
    """

    role = "humanize_test_" + uuid4().hex[:12]
    if not banco.execute(
        "SELECT rolsuper FROM pg_roles WHERE rolname=current_user"
    ).fetchone()["rolsuper"]:
        pytest.skip(
            "Teste de papel requer superusuário em instância exclusivamente de teste"
        )
    banco.execute(
        sql.SQL("CREATE ROLE {} LOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS").format(
            sql.Identifier(role)
        )
    )
    try:
        banco.execute("SELECT set_config('humanize.app_role',%s,false)", (role,))
        script = Path("database/configurar_papel_aplicacao.sql").read_text(
            encoding="utf-8"
        )
        banco.execute(script)
        banco.execute(script)
        banco.execute(sql.SQL("SET ROLE {}").format(sql.Identifier(role)))
        assert (
            banco.execute("SELECT count(*) AS n FROM solicitacoes").fetchone()["n"] == 0
        )
        session_id = str(uuid4())
        banco.execute(
            "INSERT INTO sessoes_chat(id,token_hash,etapa,expira_em) VALUES (%s,'hash','aviso_privacidade',now()+interval '1 minute')",
            (session_id,),
        )
        assert banco.execute(
            "SELECT id FROM sessoes_chat WHERE id=%s", (session_id,)
        ).fetchone()
        banco.execute("DELETE FROM sessoes_chat WHERE id=%s", (session_id,))
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            banco.execute("SELECT * FROM schema_migrations")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            banco.execute("DELETE FROM solicitacoes")
    finally:
        banco.execute("RESET ROLE")
        banco.execute(sql.SQL("DROP OWNED BY {}").format(sql.Identifier(role)))
        banco.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))


def test_importador_idempotente_dados_ficticios(banco, monkeypatch, tmp_path):
    """Importa duas vezes um catálogo fictício sem duplicar registros.

    Args:
        banco: Conexão com um schema isolado do PostgreSQL de teste.
        monkeypatch: Fixture do pytest usada para substituir dependências durante o teste.
        tmp_path: Diretório temporário fornecido pelo pytest.
    """

    import json
    import sys
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from scripts import importar_catalogo

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url_unpooled",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    arquivo = tmp_path / "catalogo-teste.json"
    arquivo.write_text(
        json.dumps(
            {
                "categorias": [{"slug": "teste", "nome": "Categoria fictícia"}],
                "aplicacoes": [{"slug": "teste", "nome": "Aplicação fictícia"}],
                "produtos": [
                    {
                        "slug": "produto-ficticio",
                        "nome": "Produto fictício",
                        "categoria": "teste",
                        "aplicacoes": ["teste"],
                        "especificacoes": {"teste": True},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["importar_catalogo", str(arquivo)])
    importar_catalogo.main()
    importar_catalogo.main()
    assert banco.execute("SELECT count(*) AS n FROM produtos").fetchone()["n"] == 1
    assert (
        banco.execute("SELECT count(*) AS n FROM produto_aplicacoes").fetchone()["n"]
        == 1
    )
    assert banco.execute("SELECT especificacoes FROM produtos").fetchone()[
        "especificacoes"
    ] == {"teste": True}


def test_rag_postgres_normalizacao_busca_e_atualizacao(banco, monkeypatch):
    """Executa o SQL real com acentos, relações, dimensões e mudanças do catálogo."""
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from src.services.retrieval_service import recuperar_contexto
    from src.repositories.catalogo_repository import resumo_catalogo

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    app = banco.execute(
        "INSERT INTO aplicacoes(nome,slug) VALUES ('DRENAGEM PLUVIAL','pluvial') RETURNING id"
    ).fetchone()["id"]
    produto = banco.execute(
        """INSERT INTO produtos(nome,slug,descricao,medidas)
        VALUES ('CAIXA ÁGUA','agua','Produto fictício',%s) RETURNING id""",
        (Jsonb({"largura_cm": 40}),),
    ).fetchone()["id"]
    banco.execute("INSERT INTO produto_aplicacoes VALUES (%s,%s)", (produto, app))
    banco.execute(
        "INSERT INTO produtos(nome,slug,ativo) VALUES ('Água oculta','oculto',false)"
    )
    assert resumo_catalogo(["agua"])[0]["slug"] == "agua"
    assert resumo_catalogo(["40"])[0]["slug"] == "agua"
    resultado = recuperar_contexto("Preciso escoar água da chuva")
    assert [p["slug"] for p in resultado["produtos"]] == ["agua"]
    assert resultado["produtos"][0]["aplicacoes"][0]["slug"] == "pluvial"
    assert "imagem_url" not in resultado["produtos"][0]
    assert resumo_catalogo(["inexistente"]) == []
    assert resumo_catalogo(["' OR TRUE --"]) == []
    banco.execute("UPDATE produtos SET nome='Produto revisado' WHERE id=%s", (produto,))
    assert resumo_catalogo(["revisado"])[0]["nome"] == "Produto revisado"
    banco.execute("UPDATE produtos SET ativo=false WHERE id=%s", (produto,))
    assert recuperar_contexto("Drenagem")["sem_resultados"]
    banco.execute("UPDATE produtos SET ativo=true WHERE id=%s", (produto,))
    assert not recuperar_contexto("Drenagem")["sem_resultados"]
    banco.execute("INSERT INTO produtos(nome,slug) VALUES ('Novo dreno','novo-dreno')")
    assert resumo_catalogo(["novo"])[0]["slug"] == "novo-dreno"
    assert len(resumo_catalogo()) == 2


def test_sessoes_independentes_expiracao_e_consentimento(banco, monkeypatch):
    """Confere isolamento de credenciais/contexto, TTL e etapa sem chamadas de IA."""
    from psycopg.conninfo import make_conninfo
    from src.config.env import settings
    from src.repositories import chat_repository as repo
    from src.utils.app_error import AppError

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    monkeypatch.setattr(
        settings,
        "database_url",
        make_conninfo(
            os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
        ),
    )
    a, ta = repo.criar()
    b, tb = repo.criar()
    with pytest.raises(AppError):
        repo.reservar(a, ta, "chave-antes-consentimento", "Olá")
    repo.consentir(a, ta, True)
    repo.salvar_contato(
        a, ta, {"nome_cliente": "Pessoa Fictícia", "telefone": "11999991234"}
    )
    banco.execute(
        "UPDATE sessoes_chat SET triagem=%s WHERE id=%s",
        (Jsonb({"necessidade": "Drenagem"}), a),
    )
    with pytest.raises(AppError):
        repo.reservar(a, tb, "chave-credencial-divergente", "Olá")
    assert (
        banco.execute("SELECT triagem FROM sessoes_chat WHERE id=%s", (b,)).fetchone()[
            "triagem"
        ]
        is None
    )
    banco.execute(
        "UPDATE sessoes_chat SET expira_em=now()-interval '1 second' WHERE id=%s", (a,)
    )
    with pytest.raises(AppError) as erro:
        repo.reservar(a, ta, "chave-sessao-expirada", "Olá")
    assert erro.value.codigo == "SESSAO_INVALIDA"
    assert repo.consentir(b, tb, False) == "expirado"

def test_migration_006_idempotente_preserva_dados_existentes(banco):
    """Reaplica a correcao de schema sem alterar registros existentes."""
    from uuid import uuid4

    sid = uuid4()
    banco.execute(
        "INSERT INTO sessoes_chat(id,token_hash,etapa,expira_em) VALUES (%s,%s,%s,now()+interval '1 hour')",
        (sid, "hash-ficticio", "conversa"),
    )
    solicitacao = banco.execute(
        "INSERT INTO solicitacoes(nome_cliente,telefone,mensagem_inicial,consentimento_dados) VALUES (%s,%s,%s,true) RETURNING id",
        ("Pessoa de teste", "11999990000", "Teste"),
    ).fetchone()["id"]
    banco.execute(
        "INSERT INTO relatorios(solicitacao_id,resumo,dados_triagem,gerado_por_ia) VALUES (%s,%s,%s,true)",
        (solicitacao, "Resumo de teste", Jsonb({"necessidade": "teste"})),
    )

    migration = Path("database/migrations/006_reparar_schema_chat.sql").read_text(
        encoding="utf-8"
    )
    banco.execute(migration)

    sessao = banco.execute(
        "SELECT token_hash,etapa FROM sessoes_chat WHERE id=%s", (sid,)
    ).fetchone()
    relatorio = banco.execute(
        "SELECT resumo,gerado_por_ia FROM relatorios WHERE solicitacao_id=%s",
        (solicitacao,),
    ).fetchone()
    assert sessao == {"token_hash": "hash-ficticio", "etapa": "conversa"}
    assert relatorio == {"resumo": "Resumo de teste", "gerado_por_ia": True}
    existe = banco.execute(
        "SELECT to_regclass('chat_operacoes') IS NOT NULL AS existe"
    ).fetchone()["existe"]
    assert existe


def test_migration_007_repara_criacao_e_detalhe_de_produto(banco, monkeypatch):
    """Repairs a missing relation, backfills history, and enables request details."""
    from hashlib import sha256
    from psycopg.conninfo import make_conninfo
    from uuid import uuid4
    from src.config.env import settings
    from src.repositories import solicitacoes_repository as solicitacoes
    from src.services.ia_service import Triagem

    produto_id = banco.execute(
        "INSERT INTO produtos(slug,nome,ativo) VALUES ('reparo-link','Produto de teste',true) RETURNING id"
    ).fetchone()["id"]
    legado_id = banco.execute(
        "INSERT INTO solicitacoes(nome_cliente,telefone,mensagem_inicial,consentimento_dados) VALUES ('Cliente teste','11999990000','Teste',true) RETURNING id"
    ).fetchone()["id"]
    banco.execute(
        "INSERT INTO relatorios(solicitacao_id,resumo,dados_triagem) VALUES (%s,%s,%s)",
        (legado_id, "Resumo legado", Jsonb({"produto_slugs": ["reparo-link"]})),
    )

    banco.execute("DROP TABLE solicitacao_produtos")
    migration = Path(
        "database/migrations/007_reparar_solicitacao_produtos.sql"
    ).read_text(encoding="utf-8")
    banco.execute(migration)
    banco.execute(migration)
    legado = banco.execute(
        "SELECT produto_id,ordem FROM solicitacao_produtos WHERE solicitacao_id=%s",
        (legado_id,),
    ).fetchone()
    assert legado == {"produto_id": produto_id, "ordem": 0}

    schema = banco.execute("SELECT current_schema() AS nome").fetchone()["nome"]
    url = make_conninfo(
        os.environ["TEST_DATABASE_URL"], options="-c search_path=" + schema
    )
    monkeypatch.setattr(settings, "database_url", url)
    sid, token = str(uuid4()), "isolated-session-token-for-test"
    triagem = Triagem(
        resumo="Solicitacao de teste",
        necessidade="Drenagem",
        produto_slug="reparo-link",
        produto_slugs=["reparo-link"],
    ).model_dump()
    banco.execute(
        """INSERT INTO sessoes_chat
        (id,token_hash,etapa,triagem,dados_contato,consentimento_em,aviso_versao,expira_em)
        VALUES (%s,%s,'contato',%s,%s,now(),'teste',now()+interval '1 hour')""",
        (
            sid,
            sha256(token.encode()).hexdigest(),
            Jsonb(triagem),
            Jsonb({"nome_cliente": "Cliente teste", "telefone": "11999990000"}),
        ),
    )
    criada = solicitacoes.criar(
        {"sessao_id": sid, "sessao_token": token, "consentimento_dados": True},
        key="request-link-regression-0001",
    )
    detalhe = solicitacoes.obter(criada["id"])
    assert [item["slug"] for item in detalhe["relatorio"]["produtos_interesse"]] == [
        "reparo-link"
    ]
    assert banco.execute(
        "SELECT count(*) AS n FROM solicitacao_produtos WHERE solicitacao_id=%s",
        (criada["id"],),
    ).fetchone()["n"] == 1
