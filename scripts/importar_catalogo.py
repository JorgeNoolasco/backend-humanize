"""Importa JSON fornecido pela equipe, em uma transação, sem inventar dados."""

import argparse
import json
from pathlib import Path

# Preserva a importação disponível para quem utiliza este módulo.
from psycopg.types.json import Jsonb  # noqa: F401

from src.config.db import get_db
from src.validators.admin_validator import ProdutoInput
from src.repositories.admin_repository import FIELDS, _values, _links


def main():
    """Lê o JSON do catálogo e aplica as inserções ou atualizações necessárias."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "arquivo", type=Path, help="JSON do catálogo fornecido pela equipe"
    )
    args = parser.parse_args()
    data = json.loads(args.arquivo.read_text(encoding="utf-8"))
    if not all(
        isinstance(data.get(k), list) for k in ("categorias", "aplicacoes", "produtos")
    ):
        raise SystemExit(
            "Esperado objeto com listas categorias, aplicacoes e produtos; adapte o mapeamento ao arquivo real."
        )
    # A importação inteira usa uma transação e prefere a conexão direta.
    with get_db(direct=True) as conn:
        # Os slugs permitem atualizar o catálogo sem duplicar categorias e produtos.
        for c in data["categorias"]:
            conn.execute(
                """INSERT INTO categorias(slug,nome,descricao,selo,ordem) VALUES(%s,%s,%s,%s,%s)
              ON CONFLICT(slug) DO UPDATE SET nome=EXCLUDED.nome,descricao=EXCLUDED.descricao,selo=EXCLUDED.selo,ordem=EXCLUDED.ordem""",
                (
                    c["slug"],
                    c["nome"],
                    c.get("descricao"),
                    c.get("selo"),
                    c.get("ordem", 0),
                ),
            )
        for a in data["aplicacoes"]:
            conn.execute(
                """INSERT INTO aplicacoes(slug,nome,descricao) VALUES(%s,%s,%s)
              ON CONFLICT(slug) DO UPDATE SET nome=EXCLUDED.nome,descricao=EXCLUDED.descricao""",
                (a["slug"], a["nome"], a.get("descricao")),
            )
        for item in data["produtos"]:
            item = dict(item)
            cat = item.pop("categoria")
            apps = item.pop("aplicacoes", [])
            cat = cat["slug"] if isinstance(cat, dict) else cat
            # As referências são resolvidas no banco para evitar associações inexistentes.
            row = conn.execute(
                "SELECT id FROM categorias WHERE slug=%s", (cat,)
            ).fetchone()
            if not row:
                raise ValueError("Categoria desconhecida: " + str(cat))
            item["categoria_id"] = row["id"]
            ids = []
            for a in apps:
                slug = a["slug"] if isinstance(a, dict) else a
                row = conn.execute(
                    "SELECT id FROM aplicacoes WHERE slug=%s", (slug,)
                ).fetchone()
                if not row:
                    raise ValueError("Aplicação desconhecida: " + str(slug))
                ids.append(row["id"])
            item["aplicacao_ids"] = ids
            d = ProdutoInput.model_validate(item).model_dump()
            update = ",".join(k + "=EXCLUDED." + k for k in FIELDS if k != "slug")
            row = conn.execute(
                "INSERT INTO produtos ("
                + ",".join(FIELDS)
                + ") VALUES ("
                + ",".join(["%s"] * len(FIELDS))
                + ") ON CONFLICT(slug) DO UPDATE SET "
                + update
                + ",atualizado_em=now() RETURNING id",
                _values(d),
            ).fetchone()
            _links(conn, row["id"], ids)
    print("Catálogo importado.")


if __name__ == "__main__":
    main()
