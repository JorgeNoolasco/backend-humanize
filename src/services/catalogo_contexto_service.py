"""Seleciona um resumo limitado do catálogo para a chamada ao modelo."""
import re
from src.config.env import settings
from src.repositories import catalogo_repository as repo


# Seleciona produtos ativos por finalidade e termos, limitando o conteúdo enviado à IA.
def buscar_relevantes(texto, finalidade, limite=None):
    limite = limite or settings.ai_catalogo_max_produtos
    produtos = repo.listar_produtos(aplicacao=finalidade if finalidade and finalidade != 'outro' else None)
    if not produtos:
        produtos = repo.listar_produtos()
    palavras = set(re.findall(r'\w{3,}', texto.casefold()))
    # Prioriza correspondências literais, mantendo ordenação estável para empates.
    produtos.sort(key=lambda p: -sum(t in (p['nome'] + ' ' + (p.get('descricao') or '')).casefold() for t in palavras))
    saida = []
    for i, produto in enumerate(produtos[:limite]):
        item = {k: produto[k] for k in ('id', 'nome', 'categoria', 'aplicacoes', 'medidas')}
        if i < 5:
            item['descricao'] = (produto.get('descricao') or '')[:300]
            item['caracteristicas'] = produto.get('caracteristicas', [])
        saida.append(item)
    return {'aplicacoes': repo.listar_aplicacoes(), 'categorias': repo.listar_categorias(), 'produtos': saida}
