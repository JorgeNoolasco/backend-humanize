"""Serviço das operações administrativas."""
from src.repositories import admin_repository as repo


def criar_produto(d): return repo.criar_produto(d)
def editar_produto(pid, d): return repo.editar_produto(pid, d)
def status_produto(pid, ativo): return repo.status_produto(pid, ativo)
def criar_categoria(d, cid=None): return repo.criar_categoria(d, cid)
def criar_usuario(d): return repo.criar_usuario(d)
def listar_usuarios(): return repo.listar_usuarios()
def atualizar_usuario(uid, ativo, usuario): return repo.atualizar_usuario(uid, ativo, usuario)
