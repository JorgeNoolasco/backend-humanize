"""Encaminha dados validados ao serviço de solicitações."""
from src.services import solicitacoes_service as service


def criar(d): return service.criar(d)
def listar(*args): return service.listar(*args)
def obter(sid): return service.obter(sid)
def atualizar(sid, dados, usuario): return service.atualizar(sid, dados, usuario)
