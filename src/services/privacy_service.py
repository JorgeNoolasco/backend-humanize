"""Redução conservadora de dados; não garante identificação completa de PII."""

# Expressões regulares apoiam a detecção de padrões, mas não garantem anonimização.
import re
import unicodedata

from src.utils.app_error import AppError


def _sem_acentos(valor):
    """Remove marcas de acentuação para apoiar a comparação de texto.

    Args:
        valor: Valor a normalizar ou filtrar.
    """

    return "".join(
        c for c in unicodedata.normalize("NFKD", valor) if not unicodedata.combining(c)
    )


def filtrar(texto, dados=None):
    """Mascara padrões pessoais e rejeita texto que mencione credenciais.

    Args:
        texto: Texto que será analisado pelo filtro.
        dados: Dados de contato ou valores conhecidos para a operação.

    Returns:
        Texto com padrões reconhecidos substituídos por marcadores.
    """

    # Usa dados já conhecidos apenas para reconhecer e substituir correspondências.
    dados = dados or {}
    for campo, value in dados.items():
        if not isinstance(value, str) or len(value.strip()) < 3:
            continue
        if "nome" in campo:
            texto = re.sub(
                r"(?<!\w)" + re.escape(value.strip()) + r"(?!\w)",
                "[DADO REMOVIDO]",
                texto,
                flags=re.I,
            )
            # Primeiro e sobrenomes conhecidos: captura variações sem exigir nome completo.
            for parte in value.split():
                if len(parte) >= 3:
                    pattern = "".join(
                        (
                            "[" + re.escape(c) + re.escape(_sem_acentos(c)) + "]"
                            if _sem_acentos(c) != c
                            else re.escape(c)
                        )
                        for c in parte
                    )
                    texto = re.sub(
                        r"(?<!\w)" + pattern + r"(?!\w)",
                        "[DADO REMOVIDO]",
                        texto,
                        flags=re.I,
                    )
        else:
            texto = re.sub(
                re.escape(value.strip()), "[DADO REMOVIDO]", texto, flags=re.I
            )
    # Remove padrões estruturados antes de enviar texto ao provedor.
    texto = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REMOVIDO]", texto)
    texto = re.sub(
        r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)", "[DADO REMOVIDO]", texto
    )
    texto = re.sub(
        r"(\b(?:rg|identidade)\s*(?:é|:)?\s*)\d{1,2}\.?\d{3}\.?\d{3}-?[\dX]\b",
        r"\1[DADO REMOVIDO]",
        texto,
        flags=re.I,
    )
    texto = re.sub(
        r"(?<!\d)(?:\+?55[ .-]?)?\(?\d{2}\)?[ .-]?9?\d{4}[ .-]?\d{4}(?!\d)",
        "[TELEFONE REMOVIDO]",
        texto,
    )
    texto = re.sub(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", "[DADO REMOVIDO]", texto)
    texto = re.sub(
        r"\b(?:rua|avenida|travessa)\s+[^,;\n]{1,100},\s*(?:n[º°o.]\s*)?\d{1,6}\b"
        r"(?!\s*(?:mm|cm|m|metros?|kg|l|litros?|x)\b)",
        "[ENDEREÇO REMOVIDO]",
        texto,
        flags=re.I,
    )
    # O vocabulário de obra passa pelo filtro. Menções a credenciais exigem reformulação.
    if re.search(
        r"\b(?:senha|credencial|api[ _-]?key|cart[aã]o de (?:cr[eé]dito|d[eé]bito)|conta banc[aá]ria|chave pix|token)\b",
        texto,
        re.I,
    ):
        raise AppError(
            "Reformule sem credenciais ou dados bancários.",
            422,
            "DADOS_PESSOAIS",
        )
    return texto
