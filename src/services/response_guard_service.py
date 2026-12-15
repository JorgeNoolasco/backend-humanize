"""Aplica controles verificáveis ao JSON, além das instruções do modelo."""

import re

from src.services.privacy_service import filtrar_estrutura
from src.services.retrieval_service import normalizar
from src.utils.app_error import AppError


def validar_resposta(resultado, contexto, dados=None):
    """Rejeita referências fora do RAG e promessas comerciais reconhecíveis.

    ValueError solicita nova tentativa no mesmo orçamento da chamada de IA.
    Este controle não prova a correção semântica de toda frase em linguagem natural.
    """
    try:
        resultado = filtrar_estrutura(resultado, dados)
    except AppError as exc:
        raise ValueError("Conteúdo pessoal na saída") from exc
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
        raise ValueError("Produto não recuperado")
    nomes = {normalizar(produtos[slug]["nome"]) for slug in slugs}
    if (
        triagem["produto_interesse"]
        and normalizar(triagem["produto_interesse"]) not in nomes
    ):
        raise ValueError("Nome de produto não confirmado")
    aplicacoes = {
        a["slug"] for p in produtos.values() for a in (p.get("aplicacoes") or [])
    }
    if triagem["aplicacao"] and triagem["aplicacao"] not in aplicacoes:
        raise ValueError("Aplicação não recuperada")
    triagem["produto_slugs"] = slugs
    triagem["produto_slug"] = slugs[0] if slugs else None
    triagem["produto_interesse"] = produtos[slugs[0]]["nome"] if slugs else None
    texto = normalizar(resultado["resposta"])
    # Preços, estoque e prazos são sempre confirmação humana neste pré-atendimento.
    if re.search(
        r"R\$\s*\d|\d+[,.]?\d*\s*(?:reais|% de desconto)", resultado["resposta"], re.I
    ):
        raise ValueError("Preço não autorizado")
    if re.search(
        r"\b(?:entrega em \d+|temos em estoque|pronta entrega|"
        r"suporta (?:carros|veiculos|cargas)|garantimos|"
        r"podemos fabricar|solicitacao (?:foi )?registrada)\b",
        texto,
    ):
        raise ValueError("Promessa não autorizada")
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
