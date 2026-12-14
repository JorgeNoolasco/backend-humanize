from fastapi.testclient import TestClient
from src.app import app
from psycopg.types.json import Jsonb


def abrir(client):
    r = client.post('/api/chat/sessoes')
    assert r.status_code == 201
    return r.json()


def test_token_hash_e_acesso(banco_teste):
    client = TestClient(app)
    sessao = abrir(client)
    sid, token = sessao['sessao_id'], sessao['token']
    with banco_teste.connection() as conn:
        row = conn.execute('SELECT token_hash,ip_hash FROM chat_sessoes WHERE id=%s', (sid,)).fetchone()
        assert row['token_hash'] != token and len(row['token_hash']) == 64
        assert len(row['ip_hash']) == 64
    path = f'/api/chat/sessoes/{sid}/status'
    assert client.get(path, headers={'X-Sessao-Token': token}).status_code == 200
    ruim = client.get(path, headers={'X-Sessao-Token': 'errado'})
    ausente = client.get('/api/chat/sessoes/7c070944-ae2f-4c06-8ef3-6b4c44ce5421/status', headers={'X-Sessao-Token': token})
    assert ruim.status_code == ausente.status_code == 404 and ruim.json() == ausente.json()


def test_expiracao_apaga_contexto(banco_teste):
    client = TestClient(app)
    sessao = abrir(client)
    with banco_teste.connection() as conn:
        conn.execute("UPDATE chat_sessoes SET expira_em=NOW()-INTERVAL '1 second', contexto=%s WHERE id=%s", (Jsonb({'dados': {'finalidade': 'drenagem'}}), sessao['sessao_id']))
    r = client.get(f"/api/chat/sessoes/{sessao['sessao_id']}/status", headers={'X-Sessao-Token':sessao['token']})
    assert r.status_code == 410
    with banco_teste.connection() as conn:
        row = conn.execute('SELECT estado,contexto FROM chat_sessoes WHERE id=%s', (sessao['sessao_id'],)).fetchone()
        assert row['estado'] == 'expirada' and row['contexto'] == {}
