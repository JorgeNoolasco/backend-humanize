"""Orquestra o turno com a IA, sem guardar credenciais ou conteúdo em logs."""
import json
import logging
import re
from src.services import ia_service, catalogo_contexto_service, relatorio_service, prompt_service

logger = logging.getLogger(__name__)
CANARIO = prompt_service.CANARIO
FALLBACK = 'Não consegui concluir a triagem agora. Deixe seu contato para um atendente continuar.'

TIPOS_LOCAIS = {
    'ventilacao_acabamento': (re.compile(r'\bventila(?:ção|cao)\b|\bacabamento\b', re.I), 'ventilação ou acabamento'),
    'drenagem': (re.compile(r'\bdrenagem\b|\bdreno\b', re.I), 'drenagem'),
    'esgoto': (re.compile(r'\besgoto\b', re.I), 'esgoto'),
    'eletrica': (re.compile(r'\belétric[ao]\b|\beletric[ao]\b', re.I), 'instalação elétrica'),
}


def preparar_resumo_local(contexto):
    """Cria rascunho limitado a rótulos fixos, sem copiar o texto do cliente."""
    textos = [m['content'] for m in contexto.get('mensagens', []) if m['role'] == 'user']
    encontrados = [(tipo, rotulo) for tipo, (padrao, rotulo) in TIPOS_LOCAIS.items()
                   if any(padrao.search(texto) for texto in textos)]
    contexto['dados'] = {}
    if len(encontrados) == 1:
        tipo, rotulo = encontrados[0]
        contexto['dados']['finalidade'] = tipo
        contexto['resumo_parcial'] = f'Possível finalidade: {rotulo}. Confirmar com o cliente.'
    else:
        contexto['resumo_parcial'] = 'Solicitação de atendimento; confirmar a finalidade com o cliente.'
    contexto['informacoes_pendentes'] = ['Confirmar os detalhes da necessidade com o cliente.']


# Texto livre pode conter dados pessoais em formas não reconhecidas pelo filtro.
# Até existir uma forma verificável de proteger esses dados, encaminha todos os
# turnos ao atendimento humano, sem chamar o provedor externo.
def turno(contexto, restantes):
    preparar_resumo_local(contexto)
    return {'mensagem': FALLBACK, 'origem': 'sistema', 'acao': 'solicitar_contato'}


# Motor anterior mantido para evolução e testes isolados; as rotas não o chamam.
def _turno_com_ia(contexto, restantes):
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
