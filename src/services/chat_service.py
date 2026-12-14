"""Orquestra o turno com a IA, sem guardar credenciais ou conteúdo em logs."""
import json
import logging
import re
from src.services import ia_service, catalogo_contexto_service, relatorio_service, prompt_service

logger = logging.getLogger(__name__)
CANARIO = prompt_service.CANARIO
FALLBACK = 'Não consegui concluir a triagem agora. Deixe seu contato para um atendente continuar.'

# Prepara contexto, consulta a IA com nova tentativa e retorna resposta ou encaminhamento.
def turno(contexto, restantes):
    mensagens = contexto['mensagens']
    # Evita encaminhar ao provedor contatos em padrões reconhecíveis; não é anonimização perfeita.
    contato = re.compile(r'(?:\+?55\s*)?(?:\(?\d{2}\)?[\s.-]*)?\d{4,5}[\s.-]*\d{4}|\bme chamo\b|\bmeu nome (?:é|e)\b|[\w.+-]+@[\w.-]+\.[a-z]{2,}', re.I)
    if any(contato.search(m['content']) for m in mensagens if m['role'] == 'user'):
        return {'mensagem': FALLBACK, 'origem': 'sistema', 'acao': 'solicitar_contato'}
    texto = ' '.join(m['content'] for m in mensagens if m['role'] == 'user')
    catalogo = catalogo_contexto_service.buscar_relevantes(texto, contexto.get('dados', {}).get('finalidade'))
    payload = prompt_service.montar_prompt(mensagens, catalogo, restantes)
    for tentativa in range(2):
        try:
            raw = ia_service.consultar_ia(payload).strip()
            if raw.startswith('```'):
                raw = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw, flags=re.I)
            resultado = relatorio_service.validar_e_fundir(json.loads(raw), contexto, catalogo['produtos'], CANARIO)
            concluir = resultado['triagem_concluida'] or resultado['precisa_atendente'] or restantes == 0
            return {'mensagem': resultado['mensagem'], 'origem': 'ia', 'acao': 'solicitar_contato' if concluir else 'continuar'}
        except Exception as exc:
            logger.warning('Falha no turno tentativa=%d tipo=%s', tentativa + 1, type(exc).__name__)
    return {'mensagem': FALLBACK, 'origem': 'sistema', 'acao': 'solicitar_contato'}
