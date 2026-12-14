# Consulta dados necessários para autenticação e autorização de usuários.

from src.config.db import get_db


# Busca o usuário e o hash pelo e-mail, ignorando diferença entre maiúsculas e minúsculas.
def buscar_por_email(email):
    with get_db() as conn:
        return conn.execute("SELECT id,nome,email,senha_hash,perfil,ativo FROM usuarios WHERE lower(email)=lower(%s)", (str(email),)).fetchone()


# Busca perfil e situação atuais do usuário, sem retornar seu hash.
def buscar_por_id(usuario_id):
    with get_db() as conn:
        return conn.execute("SELECT id,nome,email,perfil,ativo FROM usuarios WHERE id=%s", (usuario_id,)).fetchone()
