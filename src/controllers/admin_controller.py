"""Encaminha as operações administrativas ao serviço."""
from src.services import admin_service as service


def criar_produto(d): return service.criar_produto(d)
def editar_produto(pid, d): return service.editar_produto(pid, d)
def status_produto(pid, ativo): return service.status_produto(pid, ativo)
def criar_categoria(d, cid=None): return service.criar_categoria(d, cid)
def criar_usuario(d): return service.criar_usuario(d)
def listar_usuarios(): return service.listar_usuarios()
def atualizar_usuario(uid, ativo, usuario): return service.atualizar_usuario(uid, ativo, usuario)
