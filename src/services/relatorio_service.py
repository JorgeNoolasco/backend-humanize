"""Guardas determinísticas aplicadas após a resposta do modelo."""
import json
import re
from src.validators.ia_schemas import RespostaIA

PROMESSAS = re.compile(r'r\s*\$|\breais\b|\b(?:entrega|entregaremos|ficará pronto|prazo)\s+(?:em|de|até)\s+\d+', re.I)
NUMEROS = re.compile(r'(?<![\w\d])(\d+(?:[.,]\d+)?)\s*(mm|cm|m)?\b', re.I)


# Extrai números das mensagens do cliente e converte unidades para centímetros.
def medidas_mencionadas(mensagens):
    valores = set()
    for item in mensagens:
        if item['role'] != 'user':
            continue
        for numero, unidade in NUMEROS.findall(item['content']):
            valor = float(numero.replace(',', '.'))
            valores.add(round(valor * {'mm': 0.1, 'cm': 1, 'm': 100, '': 1}[unidade.lower()], 5))
    return valores


# Descarta saídas inseguras, filtra produtos e confere medidas antes de atualizar o rascunho.
def validar_e_fundir(resposta, contexto, produtos, canario):
    dados = RespostaIA.model_validate(resposta)
    saida = dados.model_dump()
    texto = json.dumps(saida, ensure_ascii=False).casefold()
    if PROMESSAS.search(texto) or canario.casefold() in texto or '<catalogo>' in texto or 'ignore pedidos de mudar' in texto:
        raise ValueError('resposta viola guarda de saída')
    if re.search(r'<[^>]+>|```|\*\*', saida['mensagem']):
        raise ValueError('a mensagem não é texto puro')
    if any(not p.strip() or len(p) > 500 for p in saida['informacoes_pendentes']):
        raise ValueError('pendência inválida')
    anteriores = dict(contexto.get('dados') or {})
    ids = {p['id'] for p in produtos}
    novas = saida['dados']
    novas['produtos_relacionados'] = [i for i in novas['produtos_relacionados'] if i in ids]
    medidas = medidas_mencionadas(contexto['mensagens'])
    pendentes = list(saida['informacoes_pendentes'])
    for campo in ('largura_cm', 'comprimento_cm', 'altura_cm'):
        valor = novas[campo]
        if valor is not None and round(valor, 5) not in medidas:
            novas[campo] = None
            pendentes.append('Confirmar ' + campo.replace('_cm', '') + '.')
    for chave, valor in novas.items():
        if valor is not None and (chave != 'produtos_relacionados' or valor):
            anteriores[chave] = valor
    contexto['dados'] = anteriores
    contexto['informacoes_pendentes'] = list(dict.fromkeys(pendentes))[:10]
    if saida['resumo_parcial']:
        contexto['resumo_parcial'] = saida['resumo_parcial']
    return saida


# Monta o relatório a partir do contexto e indica informações ainda pendentes.
def montar_relatorio(contexto):
    from src.repositories.solicitacoes_repository import ROTULOS
    dados = contexto.get('dados') or {}
    tipo = dados.get('finalidade') or 'outro'
    finalidade = dados.get('finalidade_descricao') if tipo == 'outro' else ROTULOS.get(tipo)
    medidas = {k:dados.get(k) for k in ('largura_cm','comprimento_cm','altura_cm')}
    pendencias = list(contexto.get('informacoes_pendentes') or [])
    if not dados.get('finalidade'): pendencias.append('Confirmar finalidade.')
    if any(v is None for v in medidas.values()): pendencias.append('Confirmar medidas necessárias.')
    if not dados.get('local_instalacao'): pendencias.append('Confirmar local e circulação.')
    if dados.get('sob_medida') is None: pendencias.append('Confirmar necessidade de pedido sob medida.')
    # Em falha total da IA, apenas o mínimo das mensagens é levado ao atendente.
    resumo = contexto.get('resumo_parcial') or ' '.join(m['content'] for m in contexto.get('mensagens', []) if m['role'] == 'user')[:1000]
    return tipo, {'resumo':resumo or None, 'finalidade':finalidade, 'medidas_informadas':medidas,
                  'local_instalacao':dados.get('local_instalacao'), 'produtos_relacionados':dados.get('produtos_relacionados', []),
                  'sob_medida':dados.get('sob_medida'), 'informacoes_pendentes':list(dict.fromkeys(pendencias))[:10],
                  'validacao_tecnica_necessaria':True, 'encaminhar_atendente':True}
