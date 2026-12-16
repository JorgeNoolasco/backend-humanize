"""Orquestra o atendimento e a transição das sessões de chat."""

import re
import secrets
from src.config.env import settings
from src.repositories import chat_repository as repo
from src.services.privacy_service import filtrar, filtrar_estrutura
from src.services.ia_service import consultar_ia, Triagem
from src.services.prompt_service import montar_prompt
from src.services.triagem_service import (
    validar_triagem,
    acumular_triagem,
    inferir_fatos_contextuais,
)
from src.services.retrieval_service import recuperar_contexto
from src.services.response_guard_service import (
    validar_resposta,
    pede_humano,
    sem_mais_informacoes,
)
from src.utils.app_error import AppError


def _registrar_quantidade(resumo, quantidade):
    """Guarda a quantidade no campo de resumo existente, sem mudar o contrato."""
    resumo = resumo or ""
    resumo = re.sub(
        r"(?:^|\s*\|\s*)Quantidade solicitada: \d+ unidades?\.?",
        "",
        resumo,
        flags=re.IGNORECASE,
    ).strip(" |;")
    registro = f"Quantidade solicitada: {quantidade} unidades."
    separador = " | " if resumo else ""
    limite_resumo = max(0, 2000 - len(separador) - len(registro))
    resumo = resumo[:limite_resumo].rstrip()
    return f"{resumo}{separador}{registro}"


def estado(etapa, count=0, **kwargs):
    """Monta a resposta pública de etapa e quantidade restante de mensagens.

    Args:
        etapa: Etapa atual do atendimento.
        count: Quantidade de mensagens já processadas.
        kwargs: Campos adicionais a incluir na resposta de estado.
    """

    return {
        "etapa": etapa,
        "conversa_finalizada": etapa in ("analise", "contato", "enviado"),
        "mensagens_restantes": (
            0
            if etapa in ("analise", "contato", "enviado", "expirado")
            else max(0, settings.chat_max_messages - count)
        ),
        **kwargs,
    }


MENSAGEM_INICIAL = {
    "aviso_privacidade": "Olá! Seus dados serão usados para atendimento comercial. Você concorda?",
    "coleta_dados": "Informe seu nome e telefone.",
    "conversa": "Conte como podemos ajudar com sua obra.",
}


def criar():
    """Abre uma sessão e apresenta o aviso inicial de privacidade."""

    sid, token = repo.criar()
    return estado(
        "aviso_privacidade",
        sessao_id=sid,
        sessao_token=token,
        mensagem=MENSAGEM_INICIAL["aviso_privacidade"],
    )


def consentir(sid, token, payload):
    """Encaminha o consentimento e seleciona a mensagem da próxima etapa.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
    """

    etapa = repo.consentir(sid, token, payload.consentimento)
    msg = MENSAGEM_INICIAL.get(etapa, "Sessão encerrada.")
    return estado(etapa, mensagem=msg)


def contato(sid, token, payload, editar=False):
    """Valida o contato antes de registrá-lo ou corrigi-lo.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
        editar: Indica se o contato existente deve ser corrigido.
    """

    etapa, count = repo.salvar_contato(sid, token, payload.model_dump(), editar)
    return estado(
        etapa,
        count,
        mensagem=(
            "Conte como podemos ajudar com sua obra."
            if etapa == "conversa"
            else "Contato registrado."
        ),
    )


def encaminhar(sid, token):
    """Encaminha a sessão para atendimento humano.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
    """

    return estado(
        "contato",
        repo.encaminhar(sid, token),
        mensagem="Continue para atendimento humano.",
    )


def mensagem(sid, token, payload, chave=None):
    """Reserva, filtra e processa uma mensagem sem manter a transação durante a IA.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        payload: Modelo Pydantic com os dados recebidos e validados.
        chave: Chave que identifica a operação ou a janela de limite.
    """

    if chave is not None and (
        len(chave) < 16 or len(chave) > 128 or not chave.isascii()
    ):
        raise AppError("Chave de idempotência inválida.", 422, "IDEMPOTENCIA_INVALIDA")
    # Sem chave enviada, gera uma chave própria, mas reenvios não serão deduplicados.
    chave = chave or secrets.token_urlsafe(32)
    # A reserva é persistida em uma transação curta antes da chamada externa.
    s, operacao, chave_hash, anterior = repo.reservar(
        sid, token, chave, payload.mensagem
    )
    # Um reenvio concluído devolve o resultado anterior sem repetir a chamada à IA.
    if anterior is not None:
        return anterior
    try:
        # Mensagem e histórico são filtrados antes de montar o contexto da IA.
        texto = filtrar(payload.mensagem, s["dados_contato"])
        # Pedidos diretos não dependem de IA nem de catálogo disponível.
        if pede_humano(texto) or sem_mais_informacoes(texto):

            def preparar_humano(conn, sessao):
                """Mantém o relatório anterior sem atribuir um novo relatório à IA."""
                triagem = sessao.get("triagem")
                if triagem is not None:
                    triagem, _ = validar_triagem(conn, triagem, sessao["dados_contato"])
                    triagem["encaminhar_funcionario"] = True
                count = sessao["mensagens_count"] + 1
                final = estado(
                    "contato",
                    count,
                    resposta="Podemos encaminhar para a equipe comercial. Confirme o envio para continuar.",
                    triagem=triagem
                    or Triagem(encaminhar_funcionario=True).model_dump(),
                )
                return final, sessao["contexto"], triagem, count

            return repo.finalizar(sid, token, operacao, chave_hash, preparar_humano)
        historico = [
            {
                "role": item["role"],
                "content": filtrar(item["content"], s["dados_contato"]),
            }
            for item in s["contexto"]
            if item.get("role") in ("user", "assistant")
        ]
        # A chamada ao provedor ocorre depois que a conexão da reserva foi encerrada.
        memoria = filtrar_estrutura(s.get("triagem") or {}, s["dados_contato"])
        fatos_contextuais = inferir_fatos_contextuais(texto, historico, memoria)
        fatos_triagem = fatos_contextuais
        memoria = acumular_triagem(memoria, fatos_triagem)
        if fatos_contextuais.get("quantidade"):
            memoria["resumo"] = _registrar_quantidade(
                memoria.get("resumo"), fatos_contextuais["quantidade"]
            )
        # Recupera o catálogo antes da chamada externa e valida a resposta contra ele.
        contexto_catalogo = recuperar_contexto(texto, historico, memoria, s["dados_contato"])
        memoria = acumular_triagem(memoria, Triagem().model_dump(), contexto_catalogo)
        prompt = montar_prompt(
            texto, historico, s["dados_contato"], memoria, contexto_catalogo,
            max(0, settings.chat_max_messages - s["mensagens_count"] - 1),
        )
        resultado = consultar_ia(
            prompt, validar=lambda r: validar_resposta(r, contexto_catalogo, s["dados_contato"])
        )

        # A resposta é revalidada em nova transação antes de alterar a sessão.
        def preparar(conn, sessao):
            """Valida a resposta e prepara a nova triagem e o contexto da sessão.

            Args:
                conn: Conexão PostgreSQL da transação corrente.
                sessao: Dados persistidos da sessão em processamento.
            """

            acumulada = acumular_triagem(sessao.get("triagem"), resultado["triagem"], contexto_catalogo)
            # Fatos explicitos do cliente prevalecem sobre omissao ou erro do modelo.
            acumulada.update(fatos_triagem)
            if fatos_contextuais.get("quantidade"):
                acumulada["resumo"] = _registrar_quantidade(
                    acumulada.get("resumo") or (sessao.get("triagem") or {}).get("resumo"),
                    fatos_contextuais["quantidade"],
                )
            triagem, _ = validar_triagem(conn, acumulada, sessao["dados_contato"])
            # Uma ocultação/desativação durante o HTTP invalida a resposta inteira.
            if set(triagem["produto_slugs"]) != set(
                acumulada.get("produto_slugs") or []
            ) or triagem["aplicacao"] != acumulada.get("aplicacao"):
                raise AppError(
                    "O catálogo mudou. Tente novamente ou solicite atendimento humano.",
                    503,
                    "IA_INDISPONIVEL",
                )
            resposta = filtrar(resultado["resposta"], sessao["dados_contato"])
            count = sessao["mensagens_count"] + 1
            # Pendências humanas não impedem concluir a triagem; o cliente confirma depois.
            completa = bool(
                triagem["encaminhar_funcionario"]
                and triagem["resumo"]
                and triagem["necessidade"]
            )
            etapa = (
                "analise"
                if count >= settings.chat_max_messages
                or (settings.chat_early_handoff_enabled and completa)
                else "conversa"
            )
            final = estado(etapa, count, resposta=resposta, triagem=triagem)
            contexto = (
                sessao["contexto"]
                + [
                    {"role": "user", "content": texto},
                    {"role": "assistant", "content": resposta},
                ]
            )[-6:]
            return final, contexto, triagem, count

        return repo.finalizar(sid, token, operacao, chave_hash, preparar)
    # Em falha, tenta liberar apenas a reserva pertencente a esta operação.
    except Exception:
        try:
            repo.liberar(sid, operacao, chave_hash)
        # Uma falha na liberação não deve ocultar a exceção original.
        except Exception:
            pass
        raise
