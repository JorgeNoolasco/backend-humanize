"""Persistência do chat: cada função abre e encerra sua própria transação."""

# O hash protege os valores de token e de chave usados nas consultas.
import hashlib
import logging
import secrets
import uuid

from psycopg.types.json import Jsonb

from src.config.db import get_db
from src.config.env import settings
from src.utils.app_error import AppError

logger = logging.getLogger(__name__)


def _hash(value):
    """Calcula o SHA-256 de um valor textual para armazenamento.

    Args:
        value: Valor textual usado na operação.

    Returns:
        Resumo hexadecimal SHA-256 do texto.
    """

    return hashlib.sha256(value.encode()).hexdigest()


def _sessao(conn, sid, token):
    """Autentica e bloqueia uma sessão ainda válida na transação corrente.

    Args:
        conn: Conexão PostgreSQL da transação corrente.
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.

    Returns:
        Registro da sessão, bloqueado até o fim da transação.

    Raises:
        AppError: Se a sessão ou o token forem inválidos ou a sessão tiver expirado.
    """

    # FOR UPDATE serializa as alterações concorrentes da mesma sessão.
    s = conn.execute(
        "SELECT *, processamento_expira_em > now() AS processando FROM sessoes_chat WHERE id::text=%s AND token_hash=%s AND expira_em>now() FOR UPDATE",
        (sid, _hash(token or "")),
    ).fetchone()
    if not s:
        raise AppError("Sessão inválida ou expirada.", 401, "SESSAO_INVALIDA")
    return s


def etapa_inicial():
    return "coleta_dados" if settings.chat_contact_stage == "before_ai" else "conversa"


def criar():
    """Cria uma sessão pendente de consentimento e prazo de expiração.

    Returns:
        UUID da sessão e credencial em texto.
    """

    # O UUID identifica a sessão e o token aleatório autentica o cliente.
    sid = str(uuid.uuid4())
    token = secrets.token_urlsafe(32)
    with get_db() as conn:
        conn.execute(
            """INSERT INTO sessoes_chat(id,token_hash,etapa,expira_em)
            VALUES(%s,%s,'aviso_privacidade',now()+(%s * interval '1 minute'))""",
            (sid, _hash(token), settings.chat_session_ttl_minutes),
        )
    return sid, token


def consentir(sid, token, aceita):
    """Registra consentimento ou remove a sessão em caso de recusa.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        aceita: Decisão booleana de consentimento.

    Returns:
        Próxima etapa do chat ou "expirado" em caso de recusa.

    Raises:
        AppError: Se a sessão for inválida ou não estiver na etapa de privacidade.
    """

    with get_db() as conn:
        s = _sessao(conn, sid, token)
        if s["etapa"] != "aviso_privacidade":
            raise AppError("Etapa inválida.", 409, "ETAPA_INVALIDA")
        if not aceita:
            conn.execute("DELETE FROM sessoes_chat WHERE id::text=%s", (sid,))
            return "expirado"
        etapa = etapa_inicial()
        conn.execute(
            "UPDATE sessoes_chat SET etapa=%s,consentimento_em=now(),aviso_versao=%s WHERE id=%s",
            (etapa, settings.privacy_notice_version, s["id"]),
        )
        return etapa


def salvar_contato(sid, token, dados, editar=False):
    """Registra ou corrige o contato quando a etapa permite a operação.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        dados: Dados de contato ou valores conhecidos para a operação.
        editar: Indica se o contato existente deve ser corrigido.

    Returns:
        Par contendo a etapa atual e o número de mensagens.

    Raises:
        AppError: Se a sessão for inválida, estiver ocupada ou em etapa incompatível.
    """

    with get_db() as conn:
        s = _sessao(conn, sid, token)
        # Impede alterar o contato enquanto uma resposta de IA está sendo preparada.
        if s["processando"]:
            raise AppError("Aguarde o processamento da mensagem.", 409, "CHAT_OCUPADO")
        if editar:
            permitidas = ("conversa", "analise", "contato")
        elif settings.chat_contact_stage == "before_ai":
            permitidas = ("coleta_dados", "contato")
        else:
            # In after_ai mode, POST contact is allowed after human handoff only.
            permitidas = ("contato",)
        if s["etapa"] not in permitidas:
            logger.warning(
                "chat_stage_rejected operation=%s current=%s expected=%s",
                "corrigir_contato" if editar else "registrar_contato",
                s["etapa"],
                ",".join(permitidas),
            )
            raise AppError("Etapa inválida.", 409, "ETAPA_INVALIDA")
        if not s.get("consentimento_em"):
            logger.warning(
                "chat_stage_rejected operation=%s current=%s expected=consentimento",
                "corrigir_contato" if editar else "registrar_contato",
                s["etapa"],
            )
            raise AppError(
                "Consentimento obrigatorio.", 409, "CONSENTIMENTO_OBRIGATORIO"
            )
        etapa = "conversa" if s["etapa"] == "coleta_dados" else s["etapa"]
        conn.execute(
            "UPDATE sessoes_chat SET dados_contato=%s,etapa=%s WHERE id::text=%s",
            (Jsonb(dados), etapa, sid),
        )
        return etapa, s["mensagens_count"]


def encaminhar(sid, token):
    """Muda a sessão para contato e invalida eventual reserva em andamento.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
    """

    with get_db() as conn:
        s = _sessao(conn, sid, token)
        if s["etapa"] not in ("conversa", "coleta_dados", "analise"):
            raise AppError("Etapa inválida.", 409, "ETAPA_INVALIDA")
        # Invalida a reserva; resposta tardia não pode sobrescrever o encaminhamento.
        conn.execute(
            "UPDATE sessoes_chat SET etapa='contato',processamento_id=NULL,processamento_expira_em=NULL WHERE id::text=%s",
            (sid,),
        )
        return s["mensagens_count"]


def reservar(sid, token, chave, mensagem):
    """Reserva o processamento de uma mensagem com controle de idempotência.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        chave: Chave que identifica a operação ou a janela de limite.
        mensagem: Texto da mensagem ou mensagem complementar, conforme a operação.

    Returns:
        Sessão, identificador da reserva, hash da chave e eventual resposta anterior.
    """

    # Os hashes permitem conferir reenvios sem salvar a chave ou a mensagem original.
    chave_hash = _hash(chave)
    mensagem_hash = _hash(mensagem)
    operacao = str(uuid.uuid4())
    with get_db() as conn:
        s = _sessao(conn, sid, token)
        # Uma resposta concluída com a mesma chave pode ser devolvida sem nova chamada à IA.
        anterior = conn.execute(
            "SELECT * FROM chat_operacoes WHERE sessao_id=%s AND chave_hash=%s",
            (s["id"], chave_hash),
        ).fetchone()
        if anterior:
            if anterior["mensagem_hash"] != mensagem_hash:
                raise AppError(
                    "Chave já usada com outra mensagem.", 409, "IDEMPOTENCIA_CONFLITO"
                )
            if anterior["estado"] == "concluido":
                conn.execute(
                    "UPDATE sessoes_chat SET expira_em=now()+(%s * interval '1 minute') WHERE id=%s",
                    (settings.chat_session_ttl_minutes, s["id"]),
                )
                return s, None, chave_hash, anterior["resposta"]
        # Somente a etapa conversacional consome o limite de mensagens.
        if s["etapa"] != "conversa":
            raise AppError("Etapa inválida.", 409, "ETAPA_INVALIDA")
        if s["processando"]:
            raise AppError("Aguarde o processamento da mensagem.", 409, "CHAT_OCUPADO")
        if s["mensagens_count"] >= settings.chat_max_messages:
            raise AppError("Limite da conversa atingido.", 409, "LIMITE_CHAT")
        conn.execute(
            """UPDATE sessoes_chat SET processamento_id=%s,
            processamento_expira_em=now()+(%s * interval '1 second'),
            expira_em=now()+(%s * interval '1 minute') WHERE id=%s""",
            (
                operacao,
                settings.chat_processing_lease_seconds,
                settings.chat_session_ttl_minutes,
                s["id"],
            ),
        )
        conn.execute(
            """INSERT INTO chat_operacoes(sessao_id,chave_hash,mensagem_hash,processamento_id,estado) VALUES(%s,%s,%s,%s,'processando')
          ON CONFLICT(sessao_id,chave_hash) DO UPDATE SET processamento_id=EXCLUDED.processamento_id,estado='processando',resposta=NULL,atualizado_em=now()""",
            (s["id"], chave_hash, mensagem_hash, operacao),
        )
        return s, operacao, chave_hash, None


def finalizar(sid, token, operacao, chave_hash, preparar):
    """Confirma a reserva e persiste a resposta filtrada em transação curta.

    Args:
        sid: Identificador da sessão de chat.
        token: Credencial secreta associada à sessão.
        operacao: Identificador da reserva de processamento.
        chave_hash: Resumo da chave de idempotência armazenado no banco.
        preparar: Função que valida a resposta e prepara os dados da sessão.

    Returns:
        Resposta de estado que também foi registrada para idempotência.
    """

    with get_db() as conn:
        s = _sessao(conn, sid, token)
        if (
            str(s["processamento_id"]) != operacao
            or not s["processando"]
            or s["etapa"] != "conversa"
        ):
            raise AppError(
                "Processamento expirado ou substituído.", 409, "PROCESSAMENTO_EXPIRADO"
            )
        # O resultado é validado na nova transação, após a chamada externa ter terminado.
        final, contexto, triagem, count = preparar(conn, s)
        conn.execute(
            "UPDATE sessoes_chat SET etapa=%s,mensagens_count=%s,contexto=%s,triagem=%s,processamento_id=NULL,processamento_expira_em=NULL WHERE id=%s",
            (final["etapa"], count, Jsonb(contexto), Jsonb(triagem), s["id"]),
        )
        conn.execute(
            "UPDATE chat_operacoes SET estado='concluido',resposta=%s,atualizado_em=now() WHERE sessao_id=%s AND chave_hash=%s AND processamento_id=%s",
            (Jsonb(final), s["id"], chave_hash, operacao),
        )
        return final


def liberar(sid, operacao, chave_hash):
    """Libera uma reserva ainda pertencente à operação informada.

    Args:
        sid: Identificador da sessão de chat.
        operacao: Identificador da reserva de processamento.
        chave_hash: Resumo da chave de idempotência armazenado no banco.
    """

    with get_db() as conn:
        conn.execute(
            "UPDATE sessoes_chat SET processamento_id=NULL,processamento_expira_em=NULL WHERE id::text=%s AND processamento_id=%s",
            (sid, operacao),
        )
        conn.execute(
            "DELETE FROM chat_operacoes WHERE sessao_id::text=%s AND chave_hash=%s AND processamento_id=%s AND estado='processando'",
            (sid, chave_hash, operacao),
        )
