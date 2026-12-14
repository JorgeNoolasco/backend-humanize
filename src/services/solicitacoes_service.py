"""Coordena as operações do atendimento."""
from src.repositories import solicitacoes_repository as repo


# Solicita a gravação do pedido.
def criar(d): return repo.criar(d)
# Consulta pedidos usando os filtros recebidos.
def listar(*args): return repo.listar(*args)
# Consulta o detalhe de um pedido.
def obter(sid): return repo.obter(sid)
# Solicita a atualização de um pedido.
def atualizar(sid, dados, usuario): return repo.atualizar(sid, dados, usuario)
