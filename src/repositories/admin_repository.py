from src.config.db import get_db
from src.utils.security import gerar_hash_senha
from src.utils.app_error import AppError

def criar_produto(d):
    with get_db() as conn:
        row = conn.execute("INSERT INTO produtos(categoria_id,nome,descricao,imagem_url,especificacoes) VALUES(%s,%s,%s,%s,%s) RETURNING id,nome",
            (d["categoria_id"],d["nome"],d.get("descricao"),d.get("imagem_url"),d.get("especificacoes",{}))).fetchone()
        conn.commit(); return dict(row)

def editar_produto(pid,d):
    with get_db() as conn:
        row = conn.execute("UPDATE produtos SET categoria_id=%s,nome=%s,descricao=%s,imagem_url=%s,especificacoes=%s,atualizado_em=NOW() WHERE id=%s RETURNING id,nome",
            (d["categoria_id"],d["nome"],d.get("descricao"),d.get("imagem_url"),d.get("especificacoes",{}),pid)).fetchone()
        if not row: raise AppError("Produto não encontrado.",404,"PRODUTO_NAO_ENCONTRADO")
        conn.commit(); return dict(row)

def criar_categoria(d):
    with get_db() as conn:
        row=conn.execute("INSERT INTO categorias(nome,descricao) VALUES(%s,%s) RETURNING id,nome",(d["nome"],d.get("descricao"))).fetchone()
        conn.commit(); return dict(row)

def criar_usuario(d):
    with get_db() as conn:
        row=conn.execute("INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,%s) RETURNING id,nome,email,perfil",
            (d["nome"],d["email"].lower(),gerar_hash_senha(d["senha"]),d["perfil"])).fetchone()
        conn.commit(); return dict(row)
