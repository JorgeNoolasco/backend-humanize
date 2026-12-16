"""Busca credenciais e perfis dos usuários internos."""

# Consulta dados necessários para autenticação e autorização de usuários.

from src.config.db import get_db


# Busca um usuário ativo por e-mail e inclui o hash usado na verificação de senha.
def buscar_por_email(email):
    """Busca um usuário ativo pelo e-mail para verificar suas credenciais.

    Args:
        email: Endereço de e-mail usado na busca do usuário.
    """

    with get_db() as conn:
        row = conn.execute(
            "SELECT id,nome,email,senha_hash,perfil FROM usuarios WHERE email=%s AND ativo",
            (email.lower(),),
        ).fetchone()
        return dict(row) if row else None


def listar_equipe():
    """List active employees using only the fields required for assignment."""
    with get_db() as conn:
        return conn.execute(
            "SELECT id,nome FROM usuarios WHERE ativo AND perfil='funcionario' ORDER BY nome,id"
        ).fetchall()
