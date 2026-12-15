"""Seleciona contexto público do PostgreSQL sem embeddings ou SQL do modelo."""

import json
import re
import unicodedata

from src.repositories.catalogo_repository import resumo_catalogo
from src.services.privacy_service import filtrar_estrutura

# Equivalências são pistas de busca, nunca confirmação de adequação técnica.
EQUIVALENCIAS = {
    "chuva": ("drenagem", "pluvial", "pluviais"),
    "escoamento": ("drenagem", "pluvial"),
    "escoar": ("drenagem", "pluvial"),
    "fiacao": ("eletrica", "eletricas", "cabos"),
    "cabos": ("eletrica", "eletricas", "passagem"),
    "efluentes": ("esgoto",),
    "entrada de ar": ("ventilacao",),
}
IGNORADOS = set(
    "preciso quero gostaria saber uma umas uns para por com sem que qual quais "
    "tem voces disponivel produto produtos caixa caixas concreto obra meu minha "
    "pode sobre bom dia ola medidas medida centimetros cm metros mm dado removido "
    "telefone email sim nao acho verdade agora sera sao onde como quanto custa".split()
)


def normalizar(texto: str) -> str:
    """Uniformiza acentos, caixa e separadores sem acrescentar unidades."""
    texto = unicodedata.normalize("NFKD", texto.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def extrair_termos(mensagem, historico=None, triagem=None):
    """Prioriza a mensagem atual e complementa com fatos da própria sessão."""
    # Respostas do assistente não introduzem supostos interesses na recuperação.
    fontes = [mensagem]
    fontes.extend(
        str((triagem or {}).get(campo) or "")
        for campo in (
            "necessidade",
            "aplicacao",
            "produto_interesse",
            "medidas_informadas",
        )
    )
    fontes.extend(
        item["content"]
        for item in reversed((historico or [])[-6:])
        if item.get("role") == "user"
    )
    termos = []
    for fonte in fontes:
        texto = normalizar(fonte)
        for termo, sinonimos in EQUIVALENCIAS.items():
            if re.search(r"\b" + re.escape(termo) + r"\b", texto):
                termos.extend(sinonimos)
        termos.extend(
            t
            for t in texto.split()
            if (len(t) >= 3 or t.isdigit()) and t not in IGNORADOS
        )
    return list(dict.fromkeys(termos))[:32]


def recuperar_contexto(mensagem, historico=None, triagem=None, dados=None):
    """Consulta uma vez por mensagem e limita o tamanho do contexto enviado."""
    termos = extrair_termos(mensagem, historico, triagem)
    registros = resumo_catalogo(termos)
    produtos = []
    tamanho = 0
    for registro in registros:
        produto = {k: v for k, v in registro.items() if k != "relevancia"}
        if not termos:
            # A visão genérica não precisa transmitir todas as especificações.
            produto = {
                k: produto.get(k)
                for k in (
                    "id",
                    "slug",
                    "nome",
                    "categoria",
                    "categoria_slug",
                    "aplicacoes",
                    "resumo_card",
                    "ativo",
                )
            }
        produto = filtrar_estrutura(produto, dados)
        tamanho_item = len(json.dumps(produto, ensure_ascii=False, default=str))
        # Não corta especificações no meio: itens grandes ficam para análise humana.
        if tamanho_item > 5000 or tamanho + tamanho_item > 14000:
            continue
        produtos.append(produto)
        tamanho += tamanho_item
    return {
        "modo": "busca" if termos else "visao_geral",
        "produtos": produtos,
        "sem_resultados": not produtos,
    }
