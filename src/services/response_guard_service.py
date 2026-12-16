"""Aplica controles verificáveis ao JSON, além das instruções do modelo."""

import copy
import re

from src.services.privacy_service import filtrar_estrutura
from src.services.retrieval_service import normalizar
from src.utils.app_error import AppError


class GuardRejection(ValueError):
    """Safe guard rejection with a stable code and no external content."""

    def __init__(self, codigo, correcao):
        self.codigo = codigo
        self.correcao = correcao
        super().__init__(codigo)


def validar_resposta(resultado, contexto, dados=None):
    """Rejeita referências fora do RAG e promessas comerciais reconhecíveis.

    ValueError solicita nova tentativa no mesmo orçamento da chamada de IA.
    Este controle não prova a correção semântica de toda frase em linguagem natural.
    """
    original = copy.deepcopy(resultado)
    try:
        resultado = filtrar_estrutura(resultado, dados)
    except AppError as exc:
        raise GuardRejection(
            "saida_com_dado_pessoal",
            "Remova dados pessoais e nao repita informacoes de contato.",
        ) from exc
    if resultado != original:
        raise GuardRejection(
            "saida_com_dado_pessoal",
            "Remova dados pessoais e nao repita informacoes de contato.",
        )
    triagem = resultado["triagem"]
    produtos = {p["slug"]: p for p in contexto["produtos"]}
    slugs = list(
        dict.fromkeys(
            triagem["produto_slugs"]
            + ([triagem["produto_slug"]] if triagem["produto_slug"] else [])
        )
    )
    if any(slug not in produtos for slug in slugs):
        # Rejeita a resposta inteira: apagar só o slug deixaria afirmações no texto.
        raise GuardRejection("produto_fora_do_catalogo", "Use somente produtos no catalogo desta chamada; se nenhum servir, nao recomende produto.")
    nomes = {normalizar(produtos[slug]["nome"]) for slug in slugs}
    if (
        triagem["produto_interesse"]
        and normalizar(triagem["produto_interesse"]) not in nomes
    ):
        raise GuardRejection("nome_produto_nao_confirmado", "Remova nomes de produto que nao correspondam aos candidatos do catalogo atual.")
    aplicacoes = {
        a["slug"] for p in produtos.values() for a in (p.get("aplicacoes") or [])
    }
    if triagem["aplicacao"] and triagem["aplicacao"] not in aplicacoes:
        raise GuardRejection("aplicacao_fora_do_catalogo", "Use somente aplicacoes associadas aos produtos do catalogo atual ou deixe desconhecido.")
    triagem["produto_slugs"] = slugs
    triagem["produto_slug"] = slugs[0] if slugs else None
    triagem["produto_interesse"] = produtos[slugs[0]]["nome"] if slugs else None
    texto = normalizar(resultado["resposta"])
    # Preços, estoque e prazos são sempre confirmação humana neste pré-atendimento.
    if re.search(
        r"R\$\s*\d|\d+[,.]?\d*\s*(?:reais|% de desconto)", resultado["resposta"], re.I
    ):
        raise GuardRejection("preco_nao_autorizado", "Retire preco, desconto e valores comerciais; encaminhe a duvida a equipe.")
    if re.search(
        r"\b(?:entrega em \d+|temos em estoque|pronta entrega|"
        r"suporta (?:carros|veiculos|cargas)|garantimos|"
        r"podemos fabricar|solicitacao (?:foi )?registrada)\b",
        texto,
    ):
        raise GuardRejection("promessa_nao_autorizada", "Remova garantias de estoque, prazo, desempenho, fabricacao ou registro; use somente fatos verificados.")
    return resultado


def pede_humano(texto):
    """Reconhece pedidos explícitos; a rota de encaminhamento continua disponível."""
    normalizado = normalizar(texto)
    padrao = (
        r"\b(?:quero|preciso|prefiro|gostaria)(?: de)? (?:falar|conversar) "
        r"(?:diretamente )?com (?:uma pessoa|alguem|um humano|um atendente|um funcionario)\b"
        r"|\b(?:atendimento humano|falar com atendente)\b"
    )
    for pedido in re.finditer(padrao, normalizado):
        prefixo = normalizado[: pedido.start()]
        if not re.search(r"\b(?:nao|nunca)(?: \w+){0,2} $", prefixo):
            return True
    return False


def sem_mais_informacoes(texto):
    """Evita insistir quando o cliente declara que não consegue complementar."""
    return bool(
        re.search(
            r"\b(?:nao (?:tenho|sei|possuo) mais informacoes|"
            r"isso e tudo|nao sei informar)\b",
            normalizar(texto),
        )
    )
