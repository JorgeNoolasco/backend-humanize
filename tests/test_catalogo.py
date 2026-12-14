from fastapi.testclient import TestClient
from src.app import app
from src.repositories import catalogo_repository


def produto(i, categoria=1):
    return {"id": i, "nome": "[DEMO] Produto", "categoria": {"id": categoria, "nome": "Demo"}, "aplicacoes": ["drenagem"], "medidas": "Não informado", "descricao": "Demo", "descricao_curta": "Demo", "imagem": None, "caracteristicas": [], "ativo": True}


def test_comparacao_valida_e_invalida(monkeypatch):
    monkeypatch.setattr(catalogo_repository, "buscar_por_ids", lambda ids: [produto(1), produto(2)])
    client = TestClient(app)
    assert client.get("/api/produtos/comparar?ids=1,2").status_code == 200
    assert client.get("/api/produtos/comparar?ids=1,1").status_code == 400
    assert client.get("/api/produtos/comparar?ids=1,2,3").status_code == 400
    monkeypatch.setattr(catalogo_repository, "buscar_por_ids", lambda ids: [produto(1), produto(2, 2)])
    assert client.get("/api/produtos/comparar?ids=1,2").status_code == 400


def test_imagem_nao_aceita_javascript():
    from src.validators.admin_validator import ProdutoInput
    import pytest
    with pytest.raises(ValueError):
        ProdutoInput(nome="Teste", categoria_id=1, imagem="javascript:alert(1)")
