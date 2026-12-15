"""Encaminha notas humanas relacionadas às solicitações."""

# Encaminha ao repositório a gravação de mensagens de uma solicitação.

from src.repositories.solicitacoes_repository import registrar_mensagem


# Encaminha o conteúdo, o remetente e a solicitação ao repositório para gravação.
def salvar_mensagem(solicitacao_id, remetente, conteudo):
    """Encaminha uma mensagem associada à solicitação para o repositório.

    Args:
        solicitacao_id: Identificador numérico da solicitação.
        remetente: Tipo de remetente associado à nota.
        conteudo: Conteúdo textual da nota.
    """

    return registrar_mensagem(solicitacao_id, remetente, conteudo)
