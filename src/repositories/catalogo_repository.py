"""Consulta o catálogo e suas relações no PostgreSQL."""

from src.config.db import get_db

# A consulta base reúne cada produto, sua categoria e aplicações ativas.
SELECT = """SELECT p.*, c.nome AS categoria, c.slug AS categoria_slug,
 COALESCE((SELECT jsonb_agg(jsonb_build_object('id',a.id,'slug',a.slug,'nome',a.nome) ORDER BY a.nome)
 FROM produto_aplicacoes pa JOIN aplicacoes a ON a.id=pa.aplicacao_id WHERE pa.produto_id=p.id AND a.ativo), '[]'::jsonb) AS aplicacoes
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
):
    """Monta filtros opcionais e busca produtos do catálogo.

    Args:
        categoria_id: Identificador opcional de categoria.
        aplicacao_id: Identificador opcional de aplicação.
        busca: Texto opcional para filtrar nome ou descrição.
        categoria: Slug opcional da categoria.
        aplicacao: Slug opcional da aplicação.
        include_hidden: Inclui produtos ocultos quando verdadeiro.
    """

    # Somente trechos SQL fixos são concatenados; os filtros seguem em parâmetros.
    sql = SELECT + (" WHERE TRUE" if include_hidden else " WHERE p.ativo")
    # Os valores são reunidos na mesma ordem dos marcadores %s.
    args = []
    if categoria_id is not None:
        sql += " AND p.categoria_id=%s"
        args.append(categoria_id)
    if categoria:
        sql += " AND c.slug=%s"
        args.append(categoria)
    if aplicacao_id is not None:
        sql += " AND EXISTS (SELECT 1 FROM produto_aplicacoes x WHERE x.produto_id=p.id AND x.aplicacao_id=%s)"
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


def resumo_catalogo():
    """Disponibiliza os produtos ativos para montar o contexto da IA."""

    return listar_produtos()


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
