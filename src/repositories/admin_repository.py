"""Persiste produtos, categorias e usuários administrativos."""

from psycopg.types.json import Jsonb
from src.config.db import get_db
from src.utils.security import gerar_hash_senha
from src.utils.app_error import AppError

# A ordem fixa mantém os valores alinhados às colunas das consultas.
FIELDS = (
    "categoria_id",
    "slug",
    "nome",
    "descricao",
    "imagem_url",
    "imagem_medidas",
    "resumo_card",
    "fotos",
    "volume_l",
    "capacidade",
    "medidas",
    "tamanhos",
    "opcoes",
    "especificacoes",
    "ordem",
    "ativo",
)
# Esses campos são adaptados explicitamente ao tipo JSONB do PostgreSQL.
JSON_FIELDS = {
    "fotos",
    "volume_l",
    "capacidade",
    "medidas",
    "tamanhos",
    "opcoes",
    "especificacoes",
}


def _values(d):
    """Prepara os valores do produto e adapta estruturas Python para JSONB.

    Args:
        d: Dicionário de dados validados usado na operação.
    """

    return [
        Jsonb(d.get(k)) if k in JSON_FIELDS and d.get(k) is not None else d.get(k)
        for k in FIELDS
    ]


def _links(conn, pid, ids):
    """Substitui as associações de aplicações após verificar os identificadores.

    Args:
        conn: Conexão PostgreSQL da transação corrente.
        pid: Identificador numérico do produto.
        ids: Identificadores informados para a operação.
    """

    # Não permite repetir aplicações na associação do produto.
    if len(set(ids)) != len(ids):
        raise AppError("Aplicações duplicadas.", 422, "APLICACAO_INVALIDA")
    if ids and conn.execute(
        "SELECT count(*) AS n FROM aplicacoes WHERE id=ANY(%s) AND ativo", (ids,)
    ).fetchone()["n"] != len(ids):
        raise AppError("Aplicação inválida.", 422, "APLICACAO_INVALIDA")
    # A substituição das associações participa da mesma transação do produto.
    conn.execute("DELETE FROM produto_aplicacoes WHERE produto_id=%s", (pid,))
    for aid in ids:
        conn.execute(
            "INSERT INTO produto_aplicacoes(produto_id,aplicacao_id) VALUES (%s,%s)",
            (pid, aid),
        )


def criar_produto(d):
    """Insere um produto e suas aplicações na mesma transação.

    Args:
        d: Dicionário de dados validados usado na operação.
    """

    with get_db() as conn:
        row = conn.execute(
            "INSERT INTO produtos ("
            + ",".join(FIELDS)
            + ") VALUES ("
            + ",".join(["%s"] * len(FIELDS))
            + ") RETURNING *",
            _values(d),
        ).fetchone()
        _links(conn, row["id"], d["aplicacao_ids"])
        return row


def editar_produto(pid, d):
    """Atualiza um produto e substitui suas aplicações na mesma transação.

    Args:
        pid: Identificador numérico do produto.
        d: Dicionário de dados validados usado na operação.
    """

    with get_db() as conn:
        row = conn.execute(
            "UPDATE produtos SET "
            + ",".join(k + "=%s" for k in FIELDS)
            + ",atualizado_em=now() WHERE id=%s RETURNING *",
            _values(d) + [pid],
        ).fetchone()
        if not row:
            raise AppError("Produto não encontrado.", 404, "PRODUTO_NAO_ENCONTRADO")
        _links(conn, pid, d["aplicacao_ids"])
        return row


def ativar(pid, ativo):
    """Atualiza o indicador de visibilidade de um produto.

    Args:
        pid: Identificador numérico do produto.
        ativo: Indicador de visibilidade solicitado.
    """

    with get_db() as conn:
        row = conn.execute(
            "UPDATE produtos SET ativo=%s,atualizado_em=now() WHERE id=%s RETURNING *",
            (ativo, pid),
        ).fetchone()
        if not row:
            raise AppError("Produto não encontrado.", 404, "PRODUTO_NAO_ENCONTRADO")
        return row


def criar_categoria(d):
    """Insere uma categoria com os dados informados.

    Args:
        d: Dicionário de dados validados usado na operação.
    """

    with get_db() as conn:
        return conn.execute(
            "INSERT INTO categorias(nome,descricao,slug) VALUES(%s,%s,%s) RETURNING id,nome,slug",
            (d["nome"], d.get("descricao"), d["slug"]),
        ).fetchone()


def criar_usuario(d):
    """Insere um usuário interno armazenando apenas o hash da senha.

    Args:
        d: Dicionário de dados validados usado na operação.
    """

    with get_db() as conn:
        return conn.execute(
            "INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,%s) RETURNING id,nome,email,perfil",
            # A senha é transformada em hash antes de chegar ao banco.
            (d["nome"], d["email"].lower(), gerar_hash_senha(d["senha"]), d["perfil"]),
        ).fetchone()
