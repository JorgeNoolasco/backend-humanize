# Consulta produtos, categorias e aplicações para exibição no catálogo.

from src.config.db import get_db


# Executa uma consulta parametrizada e devolve as linhas como dicionários.
def _buscar(sql, params=()):
    with get_db() as conn:
        return conn.execute(sql, params).fetchall()


# Lista apenas aplicações ativas, ordenadas pelo nome.
def listar_aplicacoes():
    return _buscar("SELECT id,nome,slug FROM aplicacoes WHERE ativo ORDER BY nome")


# Lista apenas categorias ativas, ordenadas pelo nome.
def listar_categorias():
    return _buscar("SELECT id,nome,descricao FROM categorias WHERE ativo ORDER BY nome")


# Monta filtros parametrizados, agrega aplicações e deriva uma descrição curta.
def listar_produtos(categoria=None, aplicacao=None, busca=None, incluir_inativos=False):
    sql = """SELECT p.id,p.nome,p.descricao,p.medidas,p.imagem,p.caracteristicas,p.ativo,
      json_build_object('id',c.id,'nome',c.nome) AS categoria,
      COALESCE((SELECT json_agg(a.slug ORDER BY a.slug) FROM produto_aplicacoes pa JOIN aplicacoes a ON a.id=pa.aplicacao_id WHERE pa.produto_id=p.id AND a.ativo),'[]'::json) AS aplicacoes
      FROM produtos p JOIN categorias c ON c.id=p.categoria_id WHERE (%s OR p.ativo)"""
    params = [incluir_inativos]
    if categoria is not None:
        sql += " AND p.categoria_id=%s"
        params.append(categoria)
    if aplicacao:
        sql += " AND EXISTS (SELECT 1 FROM produto_aplicacoes x JOIN aplicacoes a ON a.id=x.aplicacao_id WHERE x.produto_id=p.id AND a.slug=%s AND a.ativo)"
        params.append(aplicacao)
    if busca:
        escaped = busca.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        sql += " AND p.nome ILIKE %s"
        params.append(f"%{escaped}%")
    rows = _buscar(sql + " ORDER BY p.nome,p.id", tuple(params))
    for row in rows:
        desc = row.get("descricao") or ""
        short = desc[:140]
        if len(desc) > 140 and " " in short:
            short = short.rsplit(" ", 1)[0]
        row["descricao_curta"] = short
    return rows


# Filtra os produtos ativos pelos IDs pedidos para comparação.
def buscar_por_ids(ids):
    return [p for p in listar_produtos() if p["id"] in ids]


# Fornece ao serviço de prompt os produtos ativos disponíveis.
def resumo_catalogo():
    return listar_produtos()
