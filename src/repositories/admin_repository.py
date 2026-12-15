"""Persiste produtos, categorias e usuários administrativos."""

from psycopg.errors import ForeignKeyViolation, UniqueViolation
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
    "medida_cm",
    "peso_aprox_kg",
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


def _salvar_produto(sql, params, aplicacao_ids):
    """Grava o produto e suas associações na mesma transação."""

    try:
        with get_db() as conn:
            row = conn.execute(sql, params).fetchone()
            if not row:
                raise AppError("Produto não encontrado.", 404, "PRODUTO_NAO_ENCONTRADO")
            _links(conn, row["id"], aplicacao_ids)
            return row
    except UniqueViolation as exc:
        if exc.diag.constraint_name == "produtos_slug_unique":
            raise AppError("Slug já cadastrado.", 409, "SLUG_REPETIDO") from exc
        raise
    except ForeignKeyViolation as exc:
        if exc.diag.constraint_name == "produtos_categoria_id_fkey":
            raise AppError("Categoria inválida.", 422, "CATEGORIA_INVALIDA") from exc
        raise


def criar_produto(d):
    """Insere um produto e suas aplicações."""

    colunas = ",".join(FIELDS)
    parametros = ",".join(["%s"] * len(FIELDS))
    return _salvar_produto(
        f"INSERT INTO produtos ({colunas}) VALUES ({parametros}) RETURNING *",
        _values(d),
        d["aplicacao_ids"],
    )


def editar_produto(pid, d):
    """Atualiza um produto e substitui suas aplicações na mesma transação.

    Args:
        pid: Identificador numérico do produto.
        d: Dicionário de dados validados usado na operação.
    """

    alteracoes = ",".join(k + "=%s" for k in FIELDS)
    return _salvar_produto(
        f"UPDATE produtos SET {alteracoes},atualizado_em=now() WHERE id=%s RETURNING *",
        _values(d) + [pid],
        d["aplicacao_ids"],
    )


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

    try:
        with get_db() as conn:
            return conn.execute(
                "INSERT INTO categorias(nome,descricao,slug) VALUES(%s,%s,%s) RETURNING id,nome,slug",
                (d["nome"], d.get("descricao"), d["slug"]),
            ).fetchone()
    except UniqueViolation as exc:
        if exc.diag.constraint_name == "categorias_slug_unique":
            raise AppError("Slug já cadastrado.", 409, "SLUG_REPETIDO") from exc
        if exc.diag.constraint_name == "categorias_nome_key":
            raise AppError("Nome já cadastrado.", 409, "NOME_REPETIDO") from exc
        raise


def criar_usuario(d):
    """Insere um usuário interno armazenando apenas o hash da senha.

    Args:
        d: Dicionário de dados validados usado na operação.
    """

    try:
        with get_db() as conn:
            return conn.execute(
                "INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,%s) RETURNING id,nome,email,perfil",
                (
                    d["nome"],
                    d["email"].lower(),
                    gerar_hash_senha(d["senha"]),
                    d["perfil"],
                ),
            ).fetchone()
    except UniqueViolation as exc:
        if exc.diag.constraint_name == "usuarios_email_key":
            raise AppError("E-mail já cadastrado.", 409, "EMAIL_REPETIDO") from exc
        raise
