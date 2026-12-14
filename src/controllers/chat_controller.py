# Prepara a conversa para o serviço de IA e retorna a resposta recebida.

from src.services.prompt_service import montar_prompt
from src.services.ia_service import consultar_ia
from src.utils.app_error import AppError

# Monta o contexto, consulta a IA e gera erro se não houver resposta.
def conversar(payload):
    # O serviço de prompt reúne as instruções e o histórico antes da chamada HTTP.
    resposta = consultar_ia(montar_prompt(payload.mensagem, payload.historico))
    if not resposta:
        raise AppError("IA indisponível.", 502, "IA_INDISPONIVEL")
    return resposta
