"""Valida novamente a triagem antes de armazenar e associa apenas catálogo real."""

import re
import unicodedata

from pydantic import ValidationError
from src.services.ia_service import Triagem
from src.services.privacy_service import filtrar
from src.utils.app_error import AppError
from src.repositories import catalogo_repository as catalogo


def inferir_fatos_contextuais(mensagem, historico=None, triagem=None):
    """Interpreta medidas e quantidades explicitas com o turno anterior como contexto."""
    texto = unicodedata.normalize("NFKD", mensagem or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c)).lower().strip()
    fatos = {}
    medidas_anteriores = (triagem or {}).get("medidas_informadas") or ""
    rotulos = ("largura", "altura", "profundidade", "comprimento")
    dimensoes = {
        rotulo: f"{valor.replace(',', '.')} {unidade}"
        for rotulo, valor, unidade in re.findall(
            r"\b(largura|altura|profundidade|comprimento)\s*:\s*(\d+(?:[.,]\d+)?)\s*(mm|cm|m)\b",
            medidas_anteriores.lower(),
        )
    }
    parseaveis = bool(dimensoes)

    todas = re.search(
        r"\b(\d{1,4}(?:[.,]\d{1,2})?)\s*cm\s+(?:nas|em)\s+(?:todas\s+as|tres)\s+dimens(?:oes)\b",
        texto,
    )
    if todas:
        valor = todas.group(1).replace(",", ".") + " cm"
        dimensoes.update({nome: valor for nome in ("largura", "altura", "profundidade")})

    for match in re.finditer(
        r"\b(\d{1,4}(?:[.,]\d{1,2})?)\s*(mm|cm|m)\s*(?:de\s*)?([^.;!?]*)",
        texto,
    ):
        valor, unidade, cauda = match.groups()
        mencionadas = [nome for nome in rotulos if re.search(r"\b" + nome + r"\b", cauda)]
        if "tres dimensoes" in cauda or "todas as dimensoes" in cauda:
            mencionadas = ["largura", "altura", "profundidade"]
        for nome in mencionadas:
            dimensoes[nome] = f"{valor.replace(',', '.')} {unidade}"

    ultima_ia = next(
        (item.get("content", "") for item in reversed(historico or [])
         if item.get("role") == "assistant"),
        "",
    )
    pergunta = unicodedata.normalize("NFKD", ultima_ia.lower())
    pergunta = "".join(c for c in pergunta if not unicodedata.combining(c))
    so_medida = re.fullmatch(
        r"\s*(\d{1,4}(?:[.,]\d{1,2})?)\s*(mm|cm|m)\s*[.!]?\s*", texto
    )
    if so_medida and not re.search(r"\b(largura|altura|profundidade|comprimento)\b", texto):
        nome = next((d for d in rotulos if re.search(r"\b" + d + r"\b", pergunta)), None)
        if nome:
            dimensoes[nome] = f"{so_medida.group(1).replace(',', '.')} {so_medida.group(2)}"

    if re.search(r"\b(?:todos|todas) iguais\b", texto) and historico and parseaveis:
        valores = set(dimensoes.values())
        if len(valores) == 1 and re.search(r"\b(dimensoes|medidas|iguais)\b", pergunta):
            dimensoes.update({nome: next(iter(valores)) for nome in ("largura", "altura", "profundidade")})

    if dimensoes:
        prefixo = medidas_anteriores + "; " if medidas_anteriores and not parseaveis and not todas else ""
        fatos["medidas_informadas"] = prefixo + "; ".join(
            f"{nome}: {dimensoes[nome]}" for nome in rotulos if nome in dimensoes
        )

    explicita = re.fullmatch(r"\s*(\d{1,6})\s*(?:unidades?|pecas?)\s*[.!]?\s*", texto)
    curta = re.fullmatch(r"\s*(\d{1,6})\s*[.!]?\s*", texto)
    if explicita:
        quantidade = int(explicita.group(1))
    elif curta and re.search(r"\b(quantidade|unidades|pecas)\b", pergunta):
        quantidade = int(curta.group(1))
    else:
        quantidade = None
    if quantidade is not None and 0 < quantidade <= 100000:
        fatos["quantidade"] = quantidade
    return fatos


def acumular_triagem(anterior, atual, contexto_catalogo=None):
    """Preserva fatos omitidos e produtos ainda presentes no RAG ativo desta rodada."""
    anterior = Triagem.model_validate(anterior or {}).model_dump()
    atual = Triagem.model_validate(atual).model_dump()
    for campo in (
        "resumo",
        "necessidade",
        "medidas_informadas",
        "quantidade",
        "local",
        "circulacao",
        "sob_medida",
    ):
        if atual[campo] is None:
            atual[campo] = anterior[campo]
    if contexto_catalogo is not None:
        ativos = {p.get("slug") for p in contexto_catalogo.get("produtos", [])}
        mudou_necessidade = bool(
            anterior["necessidade"]
            and atual["necessidade"]
            and anterior["necessidade"].strip().casefold()
            != atual["necessidade"].strip().casefold()
        )
        anteriores = anterior["produto_slugs"] + (
            [anterior["produto_slug"]] if anterior["produto_slug"] else []
        )
        atuais = atual["produto_slugs"] + (
            [atual["produto_slug"]] if atual["produto_slug"] else []
        )
        herdados = (
            [slug for slug in anteriores if slug in ativos]
            if not mudou_necessidade
            else []
        )
        atual["produto_slugs"] = list(dict.fromkeys(atuais + herdados))[:20]
        atual["produto_slug"] = atual["produto_slugs"][0] if atual["produto_slugs"] else None
    return atual


def validar_triagem(conn, raw, dados_conhecidos=None):
    """Valida a triagem, filtra seus textos e confere os slugs ativos.

    Args:
        conn: Conexão PostgreSQL da transação corrente.
        raw: Objeto de triagem recebido do provedor ou da sessão.
        dados_conhecidos: Dados de contato usados para reconhecer informações pessoais.

    Returns:
        Par com a triagem validada e os registros dos produtos ativos.
    """

    # O modelo valida tipos e limites antes de processar a triagem.
    try:
        triagem = Triagem.model_validate(raw).model_dump()
    except ValidationError as exc:
        raise AppError(
            "Relatório inválido. Solicite atendimento humano.", 422, "TRIAGEM_INVALIDA"
        ) from exc
    # Validar todos os campos textuais, incluindo cada pendência, em ambas as etapas.
    for campo, valor in triagem.items():
        if isinstance(valor, str):
            triagem[campo] = filtrar(valor, dados_conhecidos)
        elif isinstance(valor, list):
            triagem[campo] = [filtrar(item, dados_conhecidos) for item in valor]
    # Identificadores de aplicação e produto são conferidos no catálogo ativo.
    aplicacao = triagem["aplicacao"]
    if aplicacao and not catalogo.aplicacao_ativa(conn, aplicacao):
        triagem["aplicacao"] = None
    # Remove slugs repetidos preservando a ordem de sugestão.
    slugs = list(
        dict.fromkeys(
            triagem["produto_slugs"]
            + ([triagem["produto_slug"]] if triagem["produto_slug"] else [])
        )
    )
    if len(slugs) > 20:
        raise AppError("Produtos em excesso.", 422, "TRIAGEM_INVALIDA")
    produtos = catalogo.produtos_ativos(conn, slugs)
    por_slug = {p["slug"]: p for p in produtos}
    # Descarta sugestões ausentes ou ocultas, sem inventar identificadores.
    selecionados = [por_slug[slug] for slug in slugs if slug in por_slug]
    triagem["produto_slugs"] = [produto["slug"] for produto in selecionados]
    triagem["produto_slug"] = selecionados[0]["slug"] if selecionados else None
    triagem["produto_interesse"] = (
        filtrar(selecionados[0]["nome"], dados_conhecidos) if selecionados else None
    )
    return triagem, selecionados
