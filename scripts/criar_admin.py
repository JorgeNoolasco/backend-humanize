"""Cria interativamente o primeiro administrador, sem senha padrão."""

import argparse
import getpass
from urllib.parse import parse_qsl, urlencode, urlsplit

import httpx

from src.config.db import get_db
from src.config.env import settings
from src.utils.security import gerar_hash_senha


def _criar_admin_neon_https(dados):
    """Insere o administrador pela API SQL oficial do Neon."""

    url = settings.database_url_unpooled or settings.database_url
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if not host.endswith(".neon.tech"):
        raise SystemExit("Configure uma URL do Neon no .env para usar --neon-https.")

    endpoint = "https://api." + host.split(".", 1)[1] + "/sql"
    # O arquivo local de CAs só é necessário nas conexões TCP do Psycopg.
    query = [(k, v) for k, v in parse_qsl(parsed.query) if k != "sslrootcert"]
    credencial = parsed._replace(query=urlencode(query)).geturl()
    try:
        resposta = httpx.post(
            endpoint,
            headers={"Neon-Connection-String": credencial},
            json={
                "query": "INSERT INTO usuarios (nome,email,senha_hash,perfil) VALUES ($1,$2,$3,'admin')",
                "params": dados,
            },
            timeout=15,
            follow_redirects=False,
            trust_env=False,
        )
    except httpx.HTTPError:
        raise SystemExit("Falha ao acessar o Neon por HTTPS.") from None
    if not resposta.is_success:
        try:
            corpo = resposta.json()
        except ValueError:
            corpo = {}
        codigo = corpo.get("code") if isinstance(corpo, dict) else None
        mensagens = {
            "23505": "Esse e-mail já está cadastrado.",
            "42P01": "A tabela usuarios está ausente. Aplique as migrações no banco.",
            "42501": "O usuário do banco não tem permissão para cadastrar administradores.",
        }
        padrao = f"O Neon recusou a operação (HTTP {resposta.status_code})."
        raise SystemExit(
            mensagens.get(codigo, padrao) if isinstance(codigo, str) else padrao
        )


def main():
    """Solicita os dados do administrador e grava sua senha como hash."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--neon-https", action="store_true", help="Usa a API HTTPS do Neon."
    )
    args = parser.parse_args()
    nome = input("Nome do administrador: ").strip()
    email = input("E-mail do administrador: ").strip().lower()
    # A leitura oculta a senha digitada no terminal.
    senha = getpass.getpass("Senha (mínimo 12 caracteres): ")
    if len(senha) < 12:
        raise SystemExit("A senha precisa ter pelo menos 12 caracteres.")
    dados = (nome, email, gerar_hash_senha(senha))
    if args.neon_https:
        _criar_admin_neon_https(dados)
    else:
        with get_db(direct=True) as conn:
            conn.execute(
                "INSERT INTO usuarios (nome,email,senha_hash,perfil) VALUES (%s,%s,%s,'admin')",
                dados,
            )
            conn.commit()
    print("Administrador criado com sucesso.")


# A função só é executada automaticamente quando este módulo é iniciado como script.
if __name__ == "__main__":
    main()
