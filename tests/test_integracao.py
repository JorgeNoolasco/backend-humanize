# Exercita os fluxos HTTP com PostgreSQL isolado e provedor de IA simulado.

from fastapi.testclient import TestClient
from src.app import app
from src.services import ia_service
from src.middlewares.limite_chat import _historico
from src.utils.security import gerar_hash_senha


# Exercita catálogo, encaminhamento, criação, login e atendimento no banco isolado.
def test_fluxo_com_banco(banco_teste, monkeypatch):
    with banco_teste.connection() as conn:
        conn.execute("INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,'admin')", ("Admin Demo", "admin@example.com", gerar_hash_senha("senha-ficticia-123")))
    monkeypatch.setattr(ia_service, "consultar_ia", lambda _: '{"mensagem":"Entendi.","dados":{"finalidade":"drenagem"},"triagem_concluida":true}')
    _historico.clear()
    c = TestClient(app)
    catalogo = c.get("/api/produtos")
    assert catalogo.status_code == 200 and len(catalogo.json()) >= 3
    chat = c.post("/api/chat", json={"historico":[{"remetente":"cliente", "conteudo":"Preciso de drenagem"}]})
    assert chat.json()["tipo"] == "encaminhar"
    criada = c.post("/api/solicitacoes", json={"nome_cliente":"Cliente Fictício","telefone":"31900000000","aceite_lgpd":True,"relatorio":{"tipo_solicitacao":"drenagem"}})
    assert criada.status_code == 201 and "telefone" not in criada.text
    login = c.post("/api/auth/login", json={"email":"admin@example.com","senha":"senha-ficticia-123"})
    assert login.status_code == 200
    headers = {"Authorization":"Bearer " + login.json()["access_token"]}
    lista = c.get("/api/solicitacoes",headers=headers)
    assert lista.status_code == 200 and "telefone" not in lista.text
    sid = criada.json()["id"]
    detalhe = c.get(f"/api/solicitacoes/{sid}",headers=headers)
    assert detalhe.status_code == 200 and "wa.me/55" in detalhe.json()["link_whatsapp"]
    patch = c.patch(f"/api/solicitacoes/{sid}",headers=headers,json={"status":"em_atendimento"})
    assert patch.status_code == 200 and patch.json()["status"] == "em_atendimento"


# Exercita busca literal, comparação, desativação e perda imediata de acesso.
def test_catalogo_autorizacao_e_busca(banco_teste):
    with banco_teste.connection() as conn:
        conn.execute("INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,'admin')", ("Admin Demo", "admin2@example.com", gerar_hash_senha("senha-ficticia-123")))
    c = TestClient(app)
    token = c.post("/api/auth/login", json={"email":"admin2@example.com","senha":"senha-ficticia-123"}).json()["access_token"]
    headers = {"Authorization":"Bearer " + token}
    assert c.get("/api/produtos",params={"busca":"%"}).json() == []
    assert c.get("/api/produtos",params={"busca":"' OR 1=1 --"}).json() == []
    produtos = c.get("/api/produtos").json()
    assert len(c.get("/api/produtos",params={"aplicacao":"drenagem"}).json()) == 1
    assert c.get("/api/produtos/comparar",params={"ids":f'{produtos[0]["id"]},{produtos[1]["id"]}'}).status_code == 200
    assert c.get("/api/produtos/comparar",params={"ids":f'{produtos[0]["id"]},99999'}).status_code == 400
    pid = produtos[0]["id"]
    assert c.delete(f"/api/produtos/{pid}",headers=headers).status_code == 204
    assert c.get(f"/api/produtos/{pid}").status_code == 404
    with banco_teste.connection() as conn:
        conn.execute("UPDATE usuarios SET ativo=FALSE WHERE email=%s", ("admin2@example.com",))
    assert c.get("/api/auth/me",headers=headers).status_code == 401


# Exercita manutenção do produto e bloqueio de alteração por outro funcionário.
def test_crud_produto_e_responsavel(banco_teste):
    with banco_teste.connection() as conn:
        for email, perfil in [("admin3@example.com","admin"),("f1@example.com","funcionario"),("f2@example.com","funcionario")]:
            conn.execute("INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,%s)", ("Usuário Demo", email, gerar_hash_senha("senha-ficticia-123"), perfil))
    c = TestClient(app)
    # Autentica um usuário fictício e prepara o cabeçalho Bearer para o teste.
    def headers(email):
        r = c.post("/api/auth/login", json={"email":email,"senha":"senha-ficticia-123"})
        return {"Authorization":"Bearer " + r.json()["access_token"]}
    admin, f1, f2 = (headers(e) for e in ("admin3@example.com","f1@example.com","f2@example.com"))
    cat = c.get("/api/categorias").json()[0]["id"]
    aplicacao = c.get("/api/aplicacoes").json()[0]["id"]
    body = {"nome":"[DEMO] Novo", "categoria_id":cat, "aplicacoes":[aplicacao], "medidas":"Não informado", "imagem":"/img/teste.png", "descricao":"DADOS DE DEMONSTRAÇÃO", "caracteristicas":[{"nome":"Demo","valor":"Fictício"}], "ativo":True}
    assert c.post("/api/produtos", headers=f1, json=body).status_code == 403
    created = c.post("/api/produtos", headers=admin, json=body)
    assert created.status_code == 201
    pid = created.json()["id"]
    body["nome"] = "[DEMO] Atualizado"
    assert c.put(f"/api/produtos/{pid}", headers=admin, json=body).json()["nome"] == body["nome"]
    assert c.delete(f"/api/produtos/{pid}", headers=admin).status_code == 204
    assert c.patch(f"/api/produtos/{pid}/status", headers=admin, json={"ativo":True}).status_code == 204
    assert c.get(f"/api/produtos/{pid}").status_code == 200
    pedido = c.post("/api/solicitacoes", json={"nome_cliente":"Cliente Demo", "telefone":"31900000000", "aceite_lgpd":True, "relatorio":{"tipo_solicitacao":"outro"}})
    sid = pedido.json()["id"]
    assert c.patch(f"/api/solicitacoes/{sid}",headers=f1,json={"status":"em_atendimento"}).status_code == 200
    assert c.patch(f"/api/solicitacoes/{sid}",headers=f2,json={"sob_medida":True}).status_code == 403
