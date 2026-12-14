# Encaminha ao repositório a gravação de mensagens de uma solicitação.

from src.repositories.solicitacoes_repository import registrar_mensagem

# Encaminha o conteúdo, o remetente e a solicitação ao repositório para gravação.
def salvar_mensagem(solicitacao_id, remetente, conteudo):
    return registrar_mensagem(solicitacao_id, remetente, conteudo)
