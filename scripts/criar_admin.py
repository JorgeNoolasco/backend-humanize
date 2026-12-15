"""Cria interativamente o primeiro administrador, sem senha padrão."""

# Cria manualmente um administrador, sem senha padrão no repositório.

import getpass

from src.config.db import get_db
from src.utils.security import gerar_hash_senha


# Lê os dados localmente, exige senha longa e grava o hash do administrador.
def main():
    # getpass oculta a digitação; a senha não é impressa no terminal.
    """Solicita os dados do administrador e grava sua senha como hash."""

    nome = input("Nome do administrador: ").strip()
    email = input("E-mail do administrador: ").strip().lower()
    # A leitura oculta a senha digitada no terminal.
    senha = getpass.getpass("Senha (mínimo 12 caracteres): ")
    if len(senha) < 12:
        raise SystemExit("A senha precisa ter pelo menos 12 caracteres.")
    # Executa INSERT parametrizado e persiste somente o hash gerado da senha.
    with get_db(direct=True) as conn:
        conn.execute(
            "INSERT INTO usuarios (nome,email,senha_hash,perfil) VALUES (%s,%s,%s,'admin')",
            (nome, email, gerar_hash_senha(senha)),
        )
        conn.commit()
    print("Administrador criado com sucesso.")


# A função só é executada automaticamente quando este módulo é iniciado como script.
if __name__ == "__main__":
    main()
