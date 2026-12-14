"""Serviço das operações administrativas."""
from src.repositories import admin_repository as repo


# Solicita a inserção de um produto.
def criar_produto(d): return repo.criar_produto(d)
# Solicita a atualização do produto informado.
def editar_produto(pid, d): return repo.editar_produto(pid, d)
# Solicita ativação ou desativação do produto.
def status_produto(pid, ativo): return repo.status_produto(pid, ativo)
# Solicita criação ou edição da categoria.
def criar_categoria(d, cid=None): return repo.criar_categoria(d, cid)
# Solicita a criação do usuário.
def criar_usuario(d): return repo.criar_usuario(d)
# Solicita a listagem de usuários.
def listar_usuarios(): return repo.listar_usuarios()
# Solicita a mudança de atividade do usuário.
def atualizar_usuario(uid, ativo, usuario): return repo.atualizar_usuario(uid, ativo, usuario)
