from src.services.prompt_service import montar_prompt
from src.services.ia_service import consultar_ia
from src.utils.app_error import AppError

def conversar(payload):
    resposta = consultar_ia(montar_prompt(payload.mensagem, payload.historico))
    if not resposta:
        raise AppError("IA indisponível.", 502, "IA_INDISPONIVEL")
    return resposta
