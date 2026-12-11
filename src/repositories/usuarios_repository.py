from src.config.db import get_db

def buscar_por_email(email):
    with get_db() as conn:
        row = conn.execute("SELECT id,nome,email,senha_hash,perfil FROM usuarios WHERE email=%s AND ativo", (email.lower(),)).fetchone()
        return dict(row) if row else None
