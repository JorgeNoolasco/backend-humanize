"""Valida novamente a triagem antes de armazenar e associa apenas catálogo real."""

from pydantic import ValidationError
from src.services.ia_service import Triagem
from src.services.privacy_service import filtrar
from src.utils.app_error import AppError
from src.repositories import catalogo_repository as catalogo


def acumular_triagem(anterior, atual):
    """Preserva fatos omitidos; valores novos substituem os antigos sem concatenar."""
    anterior = Triagem.model_validate(anterior or {}).model_dump()
    atual = Triagem.model_validate(atual).model_dump()
    for campo in (
        "resumo",
        "necessidade",
        "medidas_informadas",
        "local",
        "circulacao",
        "sob_medida",
    ):
        if atual[campo] is None:
            atual[campo] = anterior[campo]
    # Referências de catálogo não são herdadas: precisam existir no RAG desta rodada.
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
