# Consulta produtos, categorias e aplicações para exibição no catálogo.

from src.config.db import get_db

# Executa a consulta parametrizada e tenta converter cada linha retornada em dicionário.
def _buscar(sql, params=()):
    with get_db() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]

# Lista apenas aplicações ativas, ordenadas pelo nome.
def listar_aplicacoes():
    return _buscar("SELECT id, nome, descricao FROM aplicacoes WHERE ativo ORDER BY nome")

# Lista apenas categorias ativas, ordenadas pelo nome.
def listar_categorias():
    return _buscar("SELECT id, nome, descricao FROM categorias WHERE ativo ORDER BY nome")

# Monta filtros opcionais de categoria, aplicação e busca para retornar produtos ativos.
def listar_produtos(categoria_id=None, aplicacao_id=None, busca=None):
    # LEFT JOIN permite reunir a categoria e os vínculos de aplicação do produto.
    # DISTINCT evita repetição quando um produto possui mais de uma aplicação.
    sql = """SELECT DISTINCT p.id, p.nome, p.descricao, p.imagem_url, p.especificacoes,
             c.nome AS categoria FROM produtos p
             LEFT JOIN categorias c ON c.id=p.categoria_id
             LEFT JOIN produto_aplicacoes pa ON pa.produto_id=p.id WHERE p.ativo"""
    # Somente fragmentos fixos são concatenados; os valores seguem em parâmetros %s.
    params = []
    if categoria_id:
        sql += " AND p.categoria_id=%s"; params.append(categoria_id)
    if aplicacao_id:
        sql += " AND pa.aplicacao_id=%s"; params.append(aplicacao_id)
    # ILIKE ignora maiúsculas/minúsculas; nesta versão % e _ mantêm significado de curinga.
    if busca:
        sql += " AND (p.nome ILIKE %s OR p.descricao ILIKE %s)"
        params.extend([f"%{busca}%", f"%{busca}%"])
    sql += " ORDER BY p.nome"
    return _buscar(sql, tuple(params))

# Filtra os produtos ativos pelos IDs pedidos para comparação.
def buscar_por_ids(ids):
    return _buscar("SELECT id,nome,descricao,especificacoes FROM produtos WHERE id=ANY(%s) AND ativo", (ids,))

# Fornece ao serviço de prompt os produtos ativos disponíveis.
def resumo_catalogo(): return listar_produtos()
