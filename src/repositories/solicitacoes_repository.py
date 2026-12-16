"""Persiste solicitações e organiza os dados do painel."""

from psycopg.types.json import Jsonb
from src.config.db import get_db
from src.config.env import settings
from src.services.whatsapp_service import link_cliente, normalizar_telefone
from src.middlewares.limite_chat import limitar
from src.services.triagem_service import validar_triagem
from src.utils.app_error import AppError
import hashlib
import json


def _digest(dados):
    return hashlib.sha256(
        json.dumps(dados, sort_keys=True, ensure_ascii=False, default=str).encode()
    ).hexdigest()


def criar(d, key=None, origem=None, limite=None):
    """Persiste a solicitação e, quando existente, sua triagem e produtos.

    Args:
        d: Dicionário de dados validados usado na operação.
        key: Chave de idempotência informada para a solicitação.

    Returns:
        Campos resumidos da solicitação criada ou já registrada.
    """

    # O resumo do payload detecta reutilização da chave com dados diferentes.
    digest = _digest(d)
    with get_db() as conn:
        if key:
            # Serializa os reenvios mesmo antes de existir um registro com a chave.
            conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (key,))
            existing = conn.execute(
                "SELECT id,nome_cliente,status,criado_em,idempotency_digest FROM solicitacoes WHERE idempotency_key=%s",
                (key,),
            ).fetchone()
            if existing:
                digest_salvo = existing.pop("idempotency_digest")
                # Solicitações da versão anterior incluíam o aceite no cálculo do hash.
                if digest_salvo != digest and digest_salvo != _digest(
                    {**d, "consentimento_dados": True}
                ):
                    raise AppError(
                        "Chave já usada com dados diferentes.",
                        409,
                        "IDEMPOTENCIA_CONFLITO",
                    )
                return existing
        # A chave idempotente e validada sob lock antes de contar nova solicitacao.
        if origem and limite is not None:
            limitar("solicitacao:" + origem, limite, conn=conn, escopo="solicitacao")
        # Sem sessão, a solicitação pode ser um pedido direto de atendimento humano.
        triagem = None
        produtos = []
        consentimento_em = None
        aviso_versao = settings.privacy_notice_version
        if d.get("sessao_id") or d.get("sessao_token"):
            if not (d.get("sessao_id") and d.get("sessao_token")):
                raise AppError("Sessão inválida.", 401, "SESSAO_INVALIDA")
            # A credencial é comparada pelo hash e a sessão é bloqueada para a finalização.
            token_hash = hashlib.sha256(d["sessao_token"].encode()).hexdigest()
            s = conn.execute(
                "SELECT * FROM sessoes_chat WHERE id::text=%s AND token_hash=%s AND expira_em>now() FOR UPDATE",
                (d["sessao_id"], token_hash),
            ).fetchone()
            if not s or s["etapa"] not in ("analise", "contato"):
                raise AppError(
                    "Sessão inválida ou não finalizada.", 401, "SESSAO_INVALIDA"
                )
            if s["consentimento_em"] is None:
                raise AppError(
                    "Consentimento necessário.", 422, "CONSENTIMENTO_OBRIGATORIO"
                )
            # O contato da sessão é a fonte de verdade; o cliente não pode trocá-lo silenciosamente.
            contato = s["dados_contato"] or {}
            if not contato.get("nome_cliente") or not contato.get("telefone"):
                raise AppError(
                    "Registre o contato na sessão antes de finalizar.",
                    409,
                    "CONTATO_NECESSARIO",
                )
            for campo in ("nome_cliente", "telefone", "email"):
                enviado = d.get(campo)
                original = contato.get(campo)
                if enviado is not None:
                    igual = (
                        (normalizar_telefone(enviado) == normalizar_telefone(original))
                        if campo == "telefone"
                        else (
                            str(enviado).strip().casefold()
                            == str(original or "").strip().casefold()
                        )
                    )
                    if not igual:
                        raise AppError(
                            "Para alterar o contato, atualize-o na sessão.",
                            409,
                            "CONTATO_DIVERGENTE",
                        )
                d[campo] = original
            consentimento_em = s["consentimento_em"]
            aviso_versao = s["aviso_versao"] or settings.privacy_notice_version
            conhecidos = {
                f"sessao_{k}": v for k, v in (s["dados_contato"] or {}).items()
            }
            conhecidos.update(
                {
                    f"contato_{k}": d.get(k)
                    for k in ("nome_cliente", "telefone", "email")
                }
            )
            # A triagem é filtrada e os produtos são revalidados imediatamente antes da gravação.
            if s["triagem"] is not None:
                triagem, produtos = validar_triagem(conn, s["triagem"], conhecidos)
        if triagem is not None:
            # A mensagem livre do navegador não pode preencher um relatório técnico.
            mensagem = (
                triagem.get("resumo")
                or "Resumo não disponível; encaminhado para atendimento humano."
            )
        else:
            mensagem = (
                d.get("mensagem_inicial") or "Cliente solicitou atendimento humano."
            )
        # A solicitação, o relatório e as associações são gravados na mesma transação.
        row = conn.execute(
            """INSERT INTO solicitacoes(nome_cliente,telefone,email,mensagem_inicial,consentimento_dados,consentimento_em,aviso_privacidade_versao,idempotency_key,idempotency_digest)
          VALUES (%s,%s,%s,%s,%s,COALESCE(%s,now()),%s,%s,%s) RETURNING id,nome_cliente,status,criado_em""",
            (
                d["nome_cliente"],
                d["telefone"],
                d.get("email"),
                mensagem,
                d["consentimento_dados"],
                consentimento_em,
                aviso_versao,
                key,
                digest,
            ),
        ).fetchone()
        if triagem:
            conn.execute(
                "INSERT INTO relatorios(solicitacao_id,resumo,dados_triagem,encaminhar_funcionario,gerado_por_ia) VALUES(%s,%s,%s,%s,TRUE)",
                (row["id"], mensagem, Jsonb(triagem), True),
            )
            for ordem, produto in enumerate(produtos):
                conn.execute(
                    "INSERT INTO solicitacao_produtos(solicitacao_id,produto_id,ordem) VALUES(%s,%s,%s)",
                    (row["id"], produto["id"], ordem),
                )
        # Depois da gravação, a remoção da sessão elimina também o contexto temporário.
        if d.get("sessao_id"):
            conn.execute(
                "DELETE FROM sessoes_chat WHERE id::text=%s", (d["sessao_id"],)
            )
        return row


def listar():
    """Busca os campos necessários à listagem administrativa."""

    with get_db() as conn:
        return conn.execute(
            """SELECT s.id,s.nome_cliente,s.status,s.sob_medida,s.criado_em AS data_criacao,
          r.dados_triagem->>'aplicacao' AS aplicacao,r.dados_triagem->>'necessidade' AS necessidade,
          r.dados_triagem->>'produto_interesse' AS produto_interesse,u.nome AS responsavel
          FROM solicitacoes s LEFT JOIN relatorios r ON r.solicitacao_id=s.id
          LEFT JOIN usuarios u ON u.id=s.responsavel_id ORDER BY s.criado_em DESC"""
        ).fetchall()


def contagem():
    """Conta solicitações por status diretamente no banco."""

    with get_db() as conn:
        return conn.execute(
            """SELECT COUNT(*) AS total,
            COUNT(*) FILTER (WHERE status='nova') AS novas,
            COUNT(*) FILTER (WHERE status='em_atendimento') AS em_atendimento,
            COUNT(*) FILTER (WHERE status='concluida') AS concluidas,
            COUNT(*) FILTER (WHERE status='cancelada') AS canceladas FROM solicitacoes"""
        ).fetchone()


def obter(sid):
    """Monta o detalhe de uma solicitação com contato, relatório e produtos.

    Args:
        sid: Identificador da sessão de chat.

    Returns:
        Detalhe da solicitação, ou None quando não encontrada.
    """

    with get_db() as conn:
        row = conn.execute(
            "SELECT s.*,u.nome AS responsavel_nome,r.dados_triagem AS relatorio,r.resumo AS relatorio_resumo,r.gerado_por_ia AS relatorio_ia FROM solicitacoes s LEFT JOIN usuarios u ON u.id=s.responsavel_id LEFT JOIN relatorios r ON r.solicitacao_id=s.id WHERE s.id=%s",
            (sid,),
        ).fetchone()
        if not row:
            return None
        triagem = row.pop("relatorio")
        resumo = row.pop("relatorio_resumo")
        gerado_por_ia = row.pop("relatorio_ia")
        responsavel_nome = row.pop("responsavel_nome")
        if triagem is not None and not isinstance(triagem, dict):
            triagem = {}
        produtos = conn.execute(
            """SELECT p.id,p.slug,p.nome,p.imagem_url,p.fotos,
            CASE WHEN c.id IS NULL THEN NULL ELSE jsonb_build_object('id',c.id,'slug',c.slug,'nome',c.nome) END AS categoria
            FROM solicitacao_produtos sp JOIN produtos p ON p.id=sp.produto_id
            LEFT JOIN categorias c ON c.id=p.categoria_id
            WHERE sp.solicitacao_id=%s ORDER BY sp.ordem,p.id""",
            (sid,),
        ).fetchall()
        aplicacao_slug = triagem.get("aplicacao") if isinstance(triagem, dict) else None
        aplicacao = (
            conn.execute(
                "SELECT slug,nome FROM aplicacoes WHERE slug=%s", (aplicacao_slug,)
            ).fetchone()
            if aplicacao_slug
            else None
        )
    # Quando necessário, reaproveita uma foto já cadastrada como imagem de exibição.
    for produto in produtos:
        fotos = produto.pop("fotos", None)
        if not produto["imagem_url"] and isinstance(fotos, list):
            for foto in fotos:
                candidata = (
                    foto
                    if isinstance(foto, str)
                    else (
                        foto.get("url") or foto.get("imagem_url")
                        if isinstance(foto, dict)
                        else None
                    )
                )
                if isinstance(candidata, str) and candidata.strip():
                    produto["imagem_url"] = candidata
                    break
    link = link_cliente(row["telefone"])
    row["link_whatsapp"] = link
    # O detalhe separa contato pessoal dos dados técnicos e administrativos.
    row["contato"] = {
        "nome": row["nome_cliente"],
        "telefone": row["telefone"],
        "email": row["email"],
        "consentimento_dados": row["consentimento_dados"],
        "consentimento_em": row["consentimento_em"],
        "versao_aviso_privacidade": row["aviso_privacidade_versao"],
        "link_whatsapp": link,
    }
    row["atendimento"] = {
        "sob_medida": row["sob_medida"],
        "responsavel_id": row["responsavel_id"],
        "responsavel_nome": responsavel_nome,
    }
    if triagem is not None:
        row["relatorio"] = {
            **triagem,
            "gerado_por_ia": gerado_por_ia,
            "requer_validacao_humana": True,
            "resumo": triagem.get("resumo") or resumo,
            "aplicacao_slug": aplicacao_slug,
            "aplicacao": aplicacao,
            "informacoes_pendentes": triagem.get("informacoes_pendentes") or [],
            "produtos_interesse": produtos,
        }
    else:
        row["relatorio"] = None
    return row


def atualizar(sid, d):
    """Altera campos administrativos e retorna o detalhe atualizado.

    Args:
        sid: Identificador da sessão de chat.
        d: Dicionário de dados validados usado na operação.
    """

    with get_db() as conn:
        if (
            "responsavel_id" in d
            and d["responsavel_id"] is not None
            and not conn.execute(
                "SELECT 1 FROM usuarios WHERE id=%s AND ativo AND perfil='funcionario'", (d["responsavel_id"],)
            ).fetchone()
        ):
            raise AppError("Responsável inválido.", 422, "RESPONSAVEL_INVALIDO")
        if not d:
            raise AppError("Nenhuma alteração informada.", 422, "ALTERACAO_INVALIDA")
        row = conn.execute(
            "UPDATE solicitacoes SET "
            + ",".join(k + "=%s" for k in d)
            + ",atualizado_em=now() WHERE id=%s RETURNING id",
            list(d.values()) + [sid],
        ).fetchone()
        if not row:
            raise AppError("Solicitação não encontrada.", 404, "NAO_ENCONTRADA")
    return obter(sid)


def registrar_mensagem(solicitacao_id, remetente, conteudo):
    # Preserva a possibilidade de notas humanas, sem gravar histórico do chatbot.
    """Registra uma nota de funcionário sem armazenar conversas do chatbot.

    Args:
        solicitacao_id: Identificador numérico da solicitação.
        remetente: Tipo de remetente associado à nota.
        conteudo: Conteúdo textual da nota.
    """

    if remetente != "funcionario":
        raise AppError(
            "Histórico do chatbot não é persistido.", 403, "HISTORICO_NAO_PERMITIDO"
        )
    with get_db() as conn:
        return conn.execute(
            "INSERT INTO mensagens(solicitacao_id,remetente,conteudo) VALUES(%s,%s,%s) RETURNING id",
            (solicitacao_id, remetente, conteudo),
        ).fetchone()
