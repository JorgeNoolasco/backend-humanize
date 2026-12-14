import json
import logging
import re
from pydantic import TypeAdapter
from src.services.prompt_service import montar_prompt
from src.services.ia_service import consultar_ia
from src.repositories.catalogo_repository import resumo_catalogo
from src.validators.chat_validator import RespostaIA
from src.utils.app_error import AppError
from src.config.env import settings

logger = logging.getLogger(__name__)
FALLBACK = {"tipo":"encaminhar", "mensagem":"Não consegui entender todos os detalhes. Deixe seu contato para um funcionário continuar o atendimento."}
_adapter = TypeAdapter(RespostaIA)
_promessa = re.compile(r"r\s*\$|\breais\b|\b(?:entrega|entregaremos|ficará pronto|prazo)\s+(?:em|de|até)\s+\d+", re.I)
_contato = re.compile(r"(?:\+?55\s*)?(?:\(?\d{2}\)?[\s.-]*)?\d{4,5}[\s.-]*\d{4}|\bmeu nome (?:é|e)\b|\bme chamo\b", re.I)


def conversar(payload):
    historico = payload.historico
    n = sum(h.remetente == "cliente" for h in historico)
    if n > settings.chat_max_mensagens_cliente: raise AppError("Limite de mensagens atingido.",429,"LIMITE_ATINGIDO")
    if historico[-1].remetente != "cliente": raise AppError("A última mensagem deve ser do cliente.",400,"VALIDACAO")
    # Se o cliente antecipar contato, não repassar o texto ao provedor.
    if any(_contato.search(h.conteudo) for h in historico if h.remetente == "cliente"):
        return FALLBACK
    mensagens, ids = montar_prompt(historico, resumo_catalogo(), n == settings.chat_max_mensagens_cliente)
    for tentativa in range(2):
        try:
            raw = consultar_ia(mensagens).strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
            result = _adapter.validate_python(json.loads(raw)).model_dump()
            if _promessa.search(result["mensagem"]): raise ValueError("promessa comercial")
            if result["tipo"] == "pergunta" and n == settings.chat_max_mensagens_cliente: return FALLBACK
            if result["tipo"] == "relatorio":
                report = result["relatorio"]
                report["produtos_interesse"] = [i for i in report["produtos_interesse"] if i in ids]
                report["encaminhar_funcionario"] = True
                result["mensagem"] = result["mensagem"].rstrip()[:950] + " Para finalizar, informe seu nome e telefone."
            return result
        except Exception as exc:
            logger.warning("Falha da IA tentativa=%d tipo=%s", tentativa+1, type(exc).__name__)
    return FALLBACK
