from src.config.db import get_db


def buscar_por_email(email):
    with get_db() as conn:
        return conn.execute("SELECT id,nome,email,senha_hash,perfil,ativo FROM usuarios WHERE lower(email)=lower(%s)", (str(email),)).fetchone()


def buscar_por_id(usuario_id):
    with get_db() as conn:
        return conn.execute("SELECT id,nome,email,perfil,ativo FROM usuarios WHERE id=%s", (usuario_id,)).fetchone()
