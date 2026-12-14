"""Operações parametrizadas das sessões temporárias de atendimento."""
from psycopg.types.json import Jsonb


def limpar(conn, retencao_dias):
    # O contexto expira por inatividade ou duração máxima; metadados sobrevivem só pela retenção.
    conn.execute("""UPDATE chat_sessoes SET estado='expirada', contexto='{}'::jsonb, atualizado_em=NOW()
                    WHERE estado IN ('iniciada','em_triagem','aguardando_dados') AND expira_em <= NOW()""")
    conn.execute("""DELETE FROM chat_sessoes WHERE estado IN ('expirada','finalizada','encaminhada')
                    AND atualizado_em < NOW() - (%s * INTERVAL '1 day')""", (retencao_dias,))


def criar(conn, identificador, token_hash, ip_hash, ttl):
    return conn.execute("""INSERT INTO chat_sessoes(id,token_hash,ip_hash,estado,contexto,expira_em)
        VALUES (%s,%s,%s,'iniciada',%s,NOW()+(%s * INTERVAL '1 minute')) RETURNING *""",
        (identificador, token_hash, ip_hash, Jsonb({'mensagens': [], 'dados': {}, 'informacoes_pendentes': []}), ttl)).fetchone()


def obter_bloqueada(conn, identificador):
    return conn.execute("SELECT * FROM chat_sessoes WHERE id=%s FOR UPDATE", (identificador,)).fetchone()


def reservar(conn, identificador, limite, ttl, maximo):
    return conn.execute("""UPDATE chat_sessoes SET mensagens_cliente=mensagens_cliente+1,
        estado='em_triagem', atualizado_em=NOW(),
        expira_em=LEAST(NOW()+(%s * INTERVAL '1 minute'),criado_em+(%s * INTERVAL '1 minute'))
        WHERE id=%s AND mensagens_cliente < %s AND estado IN ('iniciada','em_triagem','aguardando_dados')
        RETURNING *""", (ttl, maximo, identificador, limite)).fetchone()


def salvar_contexto(conn, identificador, contexto, estado):
    return conn.execute("UPDATE chat_sessoes SET contexto=%s, estado=%s, atualizado_em=NOW() WHERE id=%s RETURNING *",
                        (Jsonb(contexto), estado, identificador)).fetchone()
