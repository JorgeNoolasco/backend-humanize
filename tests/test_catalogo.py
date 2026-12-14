# Verifica comparação de produtos e validação de imagens do catálogo.

from fastapi.testclient import TestClient
from src.app import app
# Testa IDs válidos, repetidos, ausentes e de categorias diferentes.
def test_comparacao_valida_e_invalida(banco_teste):
    client = TestClient(app)
    produtos = client.get('/api/produtos').json()
    p1,p2 = produtos[0]['id'],produtos[1]['id']
    assert client.get(f"/api/produtos/comparar?ids={p1},{p2}").status_code == 200
    assert client.get(f"/api/produtos/comparar?ids={p1},{p1}").status_code == 400
    assert client.get(f"/api/produtos/comparar?ids={p1},{p2},99999").status_code == 400
    with banco_teste.connection() as conn:
        categoria = conn.execute("INSERT INTO categorias(nome) VALUES('Outra demonstração') RETURNING id").fetchone()['id']
        outro = conn.execute("INSERT INTO produtos(categoria_id,nome) VALUES(%s,'[DEMO] Outro') RETURNING id",(categoria,)).fetchone()['id']
    assert client.get(f"/api/produtos/comparar?ids={p1},{outro}").status_code == 400


# Confirma que uma URL com esquema javascript é rejeitada.
def test_imagem_nao_aceita_javascript():
    from src.validators.admin_validator import ProdutoInput
    import pytest
    with pytest.raises(ValueError):
        ProdutoInput(nome="Teste", categoria_id=1, imagem="javascript:alert(1)")
