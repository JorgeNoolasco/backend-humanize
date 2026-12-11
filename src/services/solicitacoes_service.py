from src.repositories.solicitacoes_repository import registrar_mensagem

def salvar_mensagem(solicitacao_id, remetente, conteudo):
    return registrar_mensagem(solicitacao_id, remetente, conteudo)
