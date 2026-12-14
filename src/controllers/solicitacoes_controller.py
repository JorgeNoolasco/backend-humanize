"""Encaminha dados validados ao serviço de solicitações."""
from src.services import solicitacoes_service as service


# Encaminha a solicitação validada ao serviço.
def criar(d): return service.criar(d)
# Repassa os filtros de listagem.
def listar(*args): return service.listar(*args)
# Solicita o detalhe de um atendimento.
def obter(sid): return service.obter(sid)
# Encaminha a alteração e o usuário responsável.
def atualizar(sid, dados, usuario): return service.atualizar(sid, dados, usuario)
