"""Coordena as operações do atendimento."""
from src.repositories import solicitacoes_repository as repo


def criar(d): return repo.criar(d)
def listar(*args): return repo.listar(*args)
def obter(sid): return repo.obter(sid)
def atualizar(sid, dados, usuario): return repo.atualizar(sid, dados, usuario)
