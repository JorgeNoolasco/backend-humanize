"""Encaminha as operações administrativas ao serviço."""
from src.services import admin_service as service


# Encaminha os dados do novo produto ao serviço.
def criar_produto(d): return service.criar_produto(d)
# Encaminha os dados de atualização ao serviço.
def editar_produto(pid, d): return service.editar_produto(pid, d)
# Encaminha a mudança de visibilidade do produto.
def status_produto(pid, ativo): return service.status_produto(pid, ativo)
# Encaminha a criação ou edição da categoria.
def criar_categoria(d, cid=None): return service.criar_categoria(d, cid)
# Encaminha a criação de usuário.
def criar_usuario(d): return service.criar_usuario(d)
# Solicita a lista de usuários sem hashes.
def listar_usuarios(): return service.listar_usuarios()
# Encaminha a mudança do estado do usuário.
def atualizar_usuario(uid, ativo, usuario): return service.atualizar_usuario(uid, ativo, usuario)
