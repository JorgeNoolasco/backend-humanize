from src.config.db import get_db

def _buscar(sql, params=()):
    with get_db() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]

def listar_aplicacoes():
    return _buscar("SELECT id, nome, descricao FROM aplicacoes WHERE ativo ORDER BY nome")

def listar_categorias():
    return _buscar("SELECT id, nome, descricao FROM categorias WHERE ativo ORDER BY nome")

def listar_produtos(categoria_id=None, aplicacao_id=None, busca=None):
    sql = """SELECT DISTINCT p.id, p.nome, p.descricao, p.imagem_url, p.especificacoes,
             c.nome AS categoria FROM produtos p
             LEFT JOIN categorias c ON c.id=p.categoria_id
             LEFT JOIN produto_aplicacoes pa ON pa.produto_id=p.id WHERE p.ativo"""
    params = []
    if categoria_id:
        sql += " AND p.categoria_id=%s"; params.append(categoria_id)
    if aplicacao_id:
        sql += " AND pa.aplicacao_id=%s"; params.append(aplicacao_id)
    if busca:
        sql += " AND (p.nome ILIKE %s OR p.descricao ILIKE %s)"
        params.extend([f"%{busca}%", f"%{busca}%"])
    sql += " ORDER BY p.nome"
    return _buscar(sql, tuple(params))

def buscar_por_ids(ids):
    return _buscar("SELECT id,nome,descricao,especificacoes FROM produtos WHERE id=ANY(%s) AND ativo", (ids,))

def resumo_catalogo(): return listar_produtos()
