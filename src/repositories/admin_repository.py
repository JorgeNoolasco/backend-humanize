# Executa no PostgreSQL as operações administrativas de catálogo e usuários.

from psycopg.types.json import Jsonb
from psycopg.errors import UniqueViolation, ForeignKeyViolation
from src.config.db import get_db
from src.utils.security import gerar_hash_senha
from src.utils.app_error import AppError


# Insere ou atualiza o produto e substitui seus vínculos com aplicações na mesma transação.
def salvar_produto(d, pid=None):
    try:
        with get_db() as conn:
            params = (d["categoria_id"],d["nome"],d["descricao"],d["medidas"],d["imagem"],Jsonb(d["caracteristicas"]),d["ativo"])
            if pid is None:
                row = conn.execute("INSERT INTO produtos(categoria_id,nome,descricao,medidas,imagem,caracteristicas,ativo) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id",params).fetchone()
            else:
                row = conn.execute("UPDATE produtos SET categoria_id=%s,nome=%s,descricao=%s,medidas=%s,imagem=%s,caracteristicas=%s,ativo=%s,atualizado_em=NOW() WHERE id=%s RETURNING id",params+(pid,)).fetchone()
            if not row:
                raise AppError("Produto não encontrado.",404,"NAO_ENCONTRADO")
            pid = row["id"]
            conn.execute("DELETE FROM produto_aplicacoes WHERE produto_id=%s",(pid,))
            for aplicacao in set(d["aplicacoes"]):
                conn.execute("INSERT INTO produto_aplicacoes(produto_id,aplicacao_id) VALUES(%s,%s)",(pid,aplicacao))
            conn.commit()
        from src.repositories.catalogo_repository import listar_produtos
        produto = next(p for p in listar_produtos(incluir_inativos=True) if p["id"] == pid)
        return {k:v for k,v in produto.items() if k != 'ativo'}
    except ForeignKeyViolation:
        raise AppError("Categoria ou aplicação inválida.",400,"VALIDACAO")


# Chama a rotina comum de gravação sem identificador para inserir um produto.
def criar_produto(d): return salvar_produto(d)
# Chama a rotina comum de gravação com o identificador do produto existente.
def editar_produto(pid,d): return salvar_produto(d,pid)


# Altera a visibilidade do produto sem excluir seu registro.
def status_produto(pid, ativo):
    with get_db() as conn:
        row=conn.execute("UPDATE produtos SET ativo=%s,atualizado_em=NOW() WHERE id=%s RETURNING id",(ativo,pid)).fetchone()
        if not row: raise AppError("Produto não encontrado.",404,"NAO_ENCONTRADO")
        conn.commit()


# Insere ou atualiza uma categoria e converte conflitos de nome em erro de validação.
def criar_categoria(d, cid=None):
    try:
        with get_db() as conn:
            if cid is None:
                row=conn.execute("INSERT INTO categorias(nome,descricao) VALUES(%s,%s) RETURNING id,nome,descricao",(d["nome"],d["descricao"])).fetchone()
            else:
                row=conn.execute("UPDATE categorias SET nome=%s,descricao=%s WHERE id=%s RETURNING id,nome,descricao",(d["nome"],d["descricao"],cid)).fetchone()
            if not row: raise AppError("Categoria não encontrada.",404,"NAO_ENCONTRADO")
            conn.commit()
            return row
    except UniqueViolation:
        raise AppError("Categoria já cadastrada.",400,"VALIDACAO")


# Armazena o usuário com senha em hash e trata conflito de e-mail.
def criar_usuario(d):
    try:
        with get_db() as conn:
            row=conn.execute("INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(%s,%s,%s,%s) RETURNING id,nome,email,perfil,ativo",(d["nome"],str(d["email"]).lower(),gerar_hash_senha(d["senha"]),d["perfil"])).fetchone()
            conn.commit()
            return row
    except UniqueViolation:
        raise AppError("E-mail já cadastrado.",400,"VALIDACAO")


# Lista dados de usuários sem o hash de senha.
def listar_usuarios():
    with get_db() as conn:
        return conn.execute("SELECT id,nome,email,perfil,ativo,criado_em FROM usuarios ORDER BY nome,id").fetchall()


# Altera a atividade com proteção do próprio usuário e do último administrador.
def atualizar_usuario(usuario_id, ativo, usuario):
    if usuario_id == usuario['id'] and not ativo:
        raise AppError('Não é possível desativar a própria conta.', 400, 'VALIDACAO')
    with get_db() as conn:
        conn.execute("SELECT id FROM usuarios WHERE perfil='admin' AND ativo FOR UPDATE").fetchall()
        alvo = conn.execute('SELECT id,nome,email,perfil,ativo FROM usuarios WHERE id=%s FOR UPDATE',(usuario_id,)).fetchone()
        if not alvo: raise AppError('Usuário não encontrado.',404,'NAO_ENCONTRADO')
        if not ativo and alvo['perfil'] == 'admin' and alvo['ativo']:
            n = conn.execute("SELECT count(*) AS n FROM usuarios WHERE perfil='admin' AND ativo").fetchone()['n']
            if n <= 1: raise AppError('Não é possível desativar o último administrador.',400,'VALIDACAO')
        alvo['ativo'] = ativo
        conn.execute('UPDATE usuarios SET ativo=%s WHERE id=%s',(ativo,usuario_id))
        conn.commit()
        return alvo
