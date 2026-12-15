"""Redução conservadora de dados; não garante identificação completa de PII."""

import re
import unicodedata

from src.utils.app_error import AppError


def _sem_acentos(valor):
    """Remove marcas de acentuação para apoiar a comparação de texto."""
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", valor)
        if not unicodedata.combining(caractere)
    )


def filtrar(texto, dados=None):
    """Mascara dados reconhecidos e rejeita credenciais ou endereço explícito."""
    if re.search(r"\bmeu\s+(?:cpf|cep|endere[c?]o)\b", texto, re.I):
        raise AppError(
            "Reformule sem informar dados pessoais ou endereço.",
            422,
            "DADOS_PESSOAIS",
        )

    dados = dados or {}
    for campo, valor in dados.items():
        if not isinstance(valor, str) or len(valor.strip()) < 3:
            continue
        if "nome" in campo:
            texto = re.sub(
                r"(?<!\w)" + re.escape(valor.strip()) + r"(?!\w)",
                "[DADO REMOVIDO]",
                texto,
                flags=re.I,
            )
            # Primeiro e sobrenomes conhecidos também são ocultados isoladamente.
            for parte in valor.split():
                if len(parte) >= 3:
                    pattern = "".join(
                        (
                            "[" + re.escape(letra) + re.escape(_sem_acentos(letra)) + "]"
                            if _sem_acentos(letra) != letra
                            else re.escape(letra)
                        )
                        for letra in parte
                    )
                    texto = re.sub(
                        r"(?<!\w)" + pattern + r"(?!\w)",
                        "[DADO REMOVIDO]",
                        texto,
                        flags=re.I,
                    )
        else:
            texto = re.sub(
                re.escape(valor.strip()), "[DADO REMOVIDO]", texto, flags=re.I
            )

    # Remove chaves Groq/OpenAI e tokens no formato JWT mesmo sem rótulo.
    texto = re.sub(
        r"\b(?:gsk_[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9_-]{10,}|"
        r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b",
        "[SEGREDO REMOVIDO]",
        texto,
    )
    texto = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REMOVIDO]", texto)
    texto = re.sub(
        r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)",
        "[DADO REMOVIDO]",
        texto,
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
    texto = re.sub(
        r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", "[DADO REMOVIDO]", texto
    )
    texto = re.sub(
        r"(?<!\d)\d{2}\.\d{3}\.\d{3}-[\dXx](?!\w)",
        "[DADO REMOVIDO]",
        texto,
    )
    texto = re.sub(r"(?<!\d)\d{5}-\d{3}(?!\d)", "[DADO REMOVIDO]", texto)
    texto = re.sub(r"(?<!\d)9\d{4}[- ]\d{4}(?!\d)", "[TELEFONE REMOVIDO]", texto)

    padrao_endereco = (
        r"\b(?:rua|avenida|travessa)\s+[^,;\n]{1,100},\s*"
        r"(?:n[º°o.]?\s*)?\d{1,6}\b"
        r"(?!\s*(?:mm|cm|m|metros?|kg|l|litros?|x)\b)"
    )
    endereco = re.search(padrao_endereco, texto, re.I)
    if endereco:
        trecho_anterior = texto[:endereco.start()]
        if not trecho_anterior.strip() or re.search(
            r"\bmeu endereço\b", trecho_anterior, re.I
        ):
            raise AppError(
                "Reformule sem informar endereço pessoal.",
                422,
                "DADOS_PESSOAIS",
            )
        texto = re.sub(padrao_endereco, "[ENDEREÇO REMOVIDO]", texto, flags=re.I)

    if re.search(
        r"\b(?:senha|credencial|api[ _-]?key|cartão de (?:crédito|débito)|"
        r"conta bancária|chave pix|token)\b",
        texto,
        re.I,
    ):
        raise AppError(
            "Reformule sem credenciais ou dados bancários.",
            422,
            "DADOS_PESSOAIS",
        )
    return texto


def filtrar_estrutura(valor, dados=None):
    """Filtra recursivamente texto em catálogo, memória e respostas estruturadas."""
    if isinstance(valor, str):
        return filtrar(valor, dados)
    if isinstance(valor, list):
        return [filtrar_estrutura(item, dados) for item in valor]
    if isinstance(valor, dict):
        return {
            filtrar(str(chave), dados): filtrar_estrutura(item, dados)
            for chave, item in valor.items()
        }
    return valor
