"""Consulta o catálogo e suas relações no PostgreSQL."""

from src.config.db import get_db

# A consulta base reúne cada produto, sua categoria e aplicações ativas.
SELECT = """SELECT p.*, c.nome AS categoria, c.slug AS categoria_slug,
 COALESCE((SELECT jsonb_agg(jsonb_build_object('id',a.id,'slug',a.slug,'nome',a.nome) ORDER BY a.nome)
 FROM produto_aplicacoes pa JOIN aplicacoes a ON a.id=pa.aplicacao_id WHERE pa.produto_id=p.id AND a.ativo), '[]'::jsonb) AS aplicacoes
 FROM produtos p LEFT JOIN categorias c ON c.id=p.categoria_id"""
SELECT_ADMIN = """SELECT p.*, c.nome AS categoria, c.slug AS categoria_slug,
 COALESCE((SELECT jsonb_agg(jsonb_build_object('id',a.id,'slug',a.slug,'nome',a.nome,'ativo',a.ativo) ORDER BY a.nome)
 FROM produto_aplicacoes pa JOIN aplicacoes a ON a.id=pa.aplicacao_id WHERE pa.produto_id=p.id), '[]'::jsonb) AS aplicacoes
 FROM produtos p LEFT JOIN categorias c ON c.id=p.categoria_id"""


def _buscar(sql, params=()):
    """Executa uma consulta de catálogo usando parâmetros separados do SQL.

    Args:
        sql: Consulta SQL contendo marcadores de parâmetros.
        params: Valores separados do texto SQL.
    """

    with get_db() as conn:
        return conn.execute(sql, params).fetchall()


def listar_aplicacoes():
    """Busca aplicações ativas ordenadas pelo nome."""

    return _buscar("SELECT id,slug,nome FROM aplicacoes WHERE ativo ORDER BY nome")


def listar_categorias():
    """Busca categorias ativas na ordem de apresentação."""

    return _buscar(
        "SELECT id,slug,nome,descricao,selo,ordem FROM categorias WHERE ativo ORDER BY ordem,nome"
    )


def listar_produtos(
    categoria_id=None,
    aplicacao_id=None,
    busca=None,
    categoria=None,
    aplicacao=None,
    include_hidden=False,
    include_inactive_applications=False,
):
    """Monta filtros opcionais e busca produtos do catálogo.

    Args:
        categoria_id: Identificador opcional de categoria.
        aplicacao_id: Identificador opcional de aplicação.
        busca: Texto opcional para filtrar nome ou descrição.
        categoria: Slug opcional da categoria.
        aplicacao: Slug opcional da aplicação.
        include_hidden: Includes hidden products when true.
        include_inactive_applications: Includes inactive links in admin views.
    """

    # Somente trechos SQL fixos são concatenados; os filtros seguem em parâmetros.
    base = SELECT_ADMIN if include_inactive_applications else SELECT
    sql = base + (" WHERE TRUE" if include_hidden else " WHERE p.ativo")
    # Os valores são reunidos na mesma ordem dos marcadores %s.
    args = []
    if categoria_id is not None:
        sql += " AND p.categoria_id=%s"
        args.append(categoria_id)
    if categoria:
        sql += " AND c.slug=%s"
        args.append(categoria)
    if aplicacao_id is not None:
        sql += " AND EXISTS (SELECT 1 FROM produto_aplicacoes x JOIN aplicacoes ax ON ax.id=x.aplicacao_id WHERE x.produto_id=p.id AND x.aplicacao_id=%s AND ax.ativo)"
        args.append(aplicacao_id)
    if aplicacao:
        sql += " AND EXISTS (SELECT 1 FROM produto_aplicacoes x JOIN aplicacoes a ON a.id=x.aplicacao_id WHERE x.produto_id=p.id AND a.slug=%s AND a.ativo)"
        args.append(aplicacao)
    if busca:
        sql += " AND (p.nome ILIKE %s OR p.descricao ILIKE %s)"
        args.extend([f"%{busca}%", f"%{busca}%"])
    # A ordenação segue o campo de apresentação e depois o nome.
    return _buscar(sql + " ORDER BY p.ordem,p.nome", args)


def buscar_produto(ref):
    """Busca um produto ativo por slug ou identificador textual.

    Args:
        ref: Slug ou identificador textual do produto.
    """

    rows = _buscar(
        SELECT + " WHERE p.ativo AND (p.slug=%s OR p.id::text=%s)", (ref, ref)
    )
    return rows[0] if rows else None


def resumo_catalogo(termos=None, limite=6):
    """Recupera candidatos ativos em uma consulta parametrizada, sem cache.

    Nome/aplicação têm peso maior que descrição/especificações. A normalização
    usa funções nativas do PostgreSQL, sem exigir a extensão unaccent. Os termos
    nunca viram SQL; strpos também não interpreta curingas fornecidos pelo cliente.
    Sem termos, devolve uma visão compacta de até 20 produtos do MVP.
    """

    termos = list(dict.fromkeys(termos or []))[:32]
    # Projeção explícita: imagens, datas e outros campos administrativos não saem.
    base = """SELECT p.id,p.slug,p.nome,p.descricao,p.resumo_card,p.ativo,
        p.volume_l,p.capacidade,p.medidas,p.tamanhos,p.opcoes,p.especificacoes,
        c.nome AS categoria,c.slug AS categoria_slug,
        COALESCE((SELECT jsonb_agg(jsonb_build_object('slug',a.slug,'nome',a.nome))
          FROM produto_aplicacoes pa JOIN aplicacoes a ON a.id=pa.aplicacao_id
          WHERE pa.produto_id=p.id AND a.ativo), '[]'::jsonb) AS aplicacoes
        FROM produtos p LEFT JOIN categorias c ON c.id=p.categoria_id AND c.ativo
        WHERE p.ativo"""

    def normalizar_sql(expressao):
        # A expressão vem apenas das constantes abaixo, nunca de dados externos.
        return (
            "regexp_replace(translate(lower(" + expressao + "),"
            "'áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ',"
            "'aaaaaeeeeiiiiooooouuuucaaaaaeeeeiiiiooooouuuuc'),"
            "'[^a-z0-9]+',' ','g')"
        )

    nome = normalizar_sql("concat_ws(' ',nome,slug)")
    aplicacao = normalizar_sql("concat_ws(' ',categoria,aplicacoes::text)")
    detalhes = normalizar_sql(
        "concat_ws(' ',descricao,resumo_card,especificacoes::text,"
        "medidas::text,tamanhos::text,opcoes::text,capacidade::text,volume_l::text)"
    )
    sql = (
        "WITH catalogo AS (" + base + "), pontuado AS (SELECT catalogo.*, "
        "COALESCE((SELECT sum("
        f"CASE WHEN strpos({nome},termo)>0 THEN 4 ELSE 0 END + "
        f"CASE WHEN strpos({aplicacao},termo)>0 THEN 3 ELSE 0 END + "
        f"CASE WHEN strpos({detalhes},termo)>0 THEN 1 ELSE 0 END"
        ") FROM unnest(%s::text[]) AS termos(termo)),0) AS relevancia FROM catalogo) "
        "SELECT * FROM pontuado WHERE cardinality(%s::text[])=0 OR relevancia>0 "
        "ORDER BY relevancia DESC,nome,id LIMIT %s"
    )
    return _buscar(sql, (termos, termos, min(max(limite, 1), 20) if termos else 20))


def aplicacao_ativa(conn, slug):
    """Verifica se um slug identifica uma aplicação ativa.

    Args:
        conn: Conexão PostgreSQL da transação corrente.
        slug: Identificador textual usado no catálogo.
    """

    return conn.execute(
        "SELECT 1 FROM aplicacoes WHERE slug=%s AND ativo", (slug,)
    ).fetchone()


def produtos_ativos(conn, slugs):
    """Busca os produtos ativos correspondentes aos slugs informados.

    Args:
        conn: Conexão PostgreSQL da transação corrente.
        slugs: Lista de slugs dos produtos a consultar.
    """

    return (
        conn.execute(
            "SELECT id,slug,nome FROM produtos WHERE ativo AND slug=ANY(%s)", (slugs,)
        ).fetchall()
        if slugs
        else []
    )
