# Grava e consulta solicitações e mensagens associadas no PostgreSQL.

from src.config.db import get_db

# Insere os dados do formulário e devolve os campos selecionados da solicitação criada.
def criar(d):
    with get_db() as conn:
        # O servidor fornece os dados do formulário como parâmetros da inserção.
        # RETURNING determina exatamente quais campos entram na resposta criada.
        row = conn.execute("""INSERT INTO solicitacoes
            (nome_cliente,telefone,email,mensagem_inicial,consentimento_dados)
            VALUES (%s,%s,%s,%s,%s)
            RETURNING id,nome_cliente,telefone,status,criado_em""",
            (d["nome_cliente"],d["telefone"],d.get("email"),d["mensagem_inicial"],d["consentimento_dados"])).fetchone()
        conn.commit()
        return dict(row)

# Lista solicitações por data, incluindo nome, telefone e status.
def listar():
    with get_db() as conn:
        return [dict(r) for r in conn.execute("SELECT id,nome_cliente,telefone,status,criado_em FROM solicitacoes ORDER BY criado_em DESC").fetchall()]

# Busca todas as colunas de uma solicitação pelo identificador.
def obter(solicitacao_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM solicitacoes WHERE id=%s", (solicitacao_id,)).fetchone()
        return dict(row) if row else None

# Insere uma mensagem vinculada à solicitação e devolve seu ID.
def registrar_mensagem(solicitacao_id, remetente, conteudo):
    with get_db() as conn:
        # Este schema armazena o conteúdo associado à solicitação na tabela mensagens.
        row = conn.execute("INSERT INTO mensagens(solicitacao_id,remetente,conteudo) VALUES(%s,%s,%s) RETURNING id",
                           (solicitacao_id,remetente,conteudo)).fetchone()
        conn.commit()
        return dict(row)
