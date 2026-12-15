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
    """Mascara padrões conhecidos e rejeita alguns contextos pessoais sensíveis.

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
        texto = re.sub(re.escape(value.strip()), "[DADO REMOVIDO]", texto, flags=re.I)
        if "nome" in campo:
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
    # Remove padrões estruturados antes de enviar texto ao provedor.
    texto = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REMOVIDO]", texto)
    texto = re.sub(
        r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)", "[DADO REMOVIDO]", texto
    )
    texto = re.sub(
        r"(?<!\d)(?:\+?55[ .-]?)?\(?\d{2}\)?[ .-]?9?\d{4}[ .-]?\d{4}(?!\d)",
        "[TELEFONE REMOVIDO]",
        texto,
    )
    texto = re.sub(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", "[DADO REMOVIDO]", texto)
    # Diante de alguns contextos sensíveis, exige reformulação em vez de encaminhar o texto.
    if re.search(
        r"\b(?:meu nome|me chamo|sou o|sou a|moro (?:na|no|em)|meu endere[cç]o|minha senha|senha|credencial|api.key|cart[aã]o|conta banc[aá]ria|ag[eê]ncia|chave pix|token|rua|avenida|travessa|cep|cpf|rg|identidade|passaporte)\b",
        texto,
        re.I,
    ):
        raise AppError(
            "Reformule sem dados pessoais, endereço ou credenciais.",
            422,
            "DADOS_PESSOAIS",
        )
    return texto
