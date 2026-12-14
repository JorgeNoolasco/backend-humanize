# Cria manualmente um administrador, sem senha padrão no repositório.

import getpass
from src.config.db import get_db, pool
from psycopg.errors import UniqueViolation
from src.utils.security import gerar_hash_senha

# Lê os dados localmente, valida a senha, grava seu hash e fecha o pool em qualquer resultado.
def main():
    nome = input("Nome do administrador: ").strip()
    email = input("E-mail do administrador: ").strip().lower()
    senha = getpass.getpass("Senha (mínimo 12 caracteres): ")
    if len(senha) < 12:
        raise SystemExit("A senha precisa ter pelo menos 12 caracteres.")
    pool.open()
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO usuarios (nome,email,senha_hash,perfil) VALUES (%s,%s,%s,'admin')",
                (nome, email, gerar_hash_senha(senha))
            )
            conn.commit()
    except UniqueViolation:
        raise SystemExit("Já existe um usuário com esse e-mail.")
    finally:
        pool.close()
    print("Administrador criado com sucesso.")

if __name__ == "__main__":
    main()
