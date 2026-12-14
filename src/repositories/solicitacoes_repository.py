# Persiste solicitações, relatórios e vínculos de produtos e consulta o atendimento.

from psycopg.types.json import Jsonb
from src.config.db import get_db
from src.services.whatsapp_service import montar_link
from src.utils.app_error import AppError
from datetime import timezone


# Converte a data para UTC e usa o sufixo Z na representação ISO 8601.
def data_utc(valor):
    return valor.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


ROTULOS = {'ventilacao_acabamento':'Ventilação e acabamento', 'drenagem':'Drenagem',
           'esgoto':'Esgoto', 'eletrica':'Instalações elétricas', 'outro':'Outro'}


# Converte a entrada v0.1 ou v0.2 para a representação persistida.
def normalizar_relatorio(r):
    """Adapta o corpo público v0.1 ou v0.2 sem confiar em campos adicionais."""
    if 'tipo_solicitacao' in r:
        tipo = r['tipo_solicitacao']
        return tipo, {'resumo':r['resumo'], 'finalidade':ROTULOS[tipo],
            'medidas_informadas':{'largura_cm':None,'comprimento_cm':None,'altura_cm':None},
            'local_instalacao':None if r['local_instalacao']=='Não informado' else r['local_instalacao'],
            'sob_medida':r['sob_medida'], 'informacoes_pendentes':r['informacoes_pendentes'],
            'produtos_relacionados':r['produtos_interesse']}
    finalidade = r.get('finalidade')
    tipo = next((slug for slug, nome in ROTULOS.items() if finalidade and finalidade.casefold() in (slug, nome.casefold())), 'outro')
    return tipo, r


# Grava solicitação, relatório e vínculos na transação recebida.
def criar_na_conexao(conn, d, tipo=None):
    r = d["relatorio"]
    inferido, r = normalizar_relatorio(r)
    tipo = tipo or inferido
    row = conn.execute("""INSERT INTO solicitacoes(nome_cliente,telefone,tipo_solicitacao,aceite_lgpd,aceite_lgpd_em)
      VALUES(%s,%s,%s,TRUE,NOW()) RETURNING id,status""",(d["nome_cliente"],d["telefone"],tipo)).fetchone()
    sid = row['id']
    conn.execute("""INSERT INTO relatorios(solicitacao_id,resumo,finalidade,medidas_informadas,local_instalacao,informacoes_pendentes,sob_medida,validacao_tecnica_necessaria,encaminhar_atendente)
      VALUES(%s,%s,%s,%s,%s,%s,%s,TRUE,TRUE)""",(sid,r.get('resumo'),r.get('finalidade'),Jsonb(r['medidas_informadas']),r.get('local_instalacao'),Jsonb(r.get('informacoes_pendentes',[])),r.get('sob_medida')))
    conn.execute("INSERT INTO solicitacao_produto(solicitacao_id,produto_id) SELECT %s,id FROM produtos WHERE id=ANY(%s) ON CONFLICT DO NOTHING",(sid,r.get('produtos_relacionados',[])))
    return {**row,"mensagem":"Solicitação enviada! Em breve entraremos em contato pelo WhatsApp."}


# Grava solicitação, relatório e vínculos de produtos em uma transação.
def criar(d):
    with get_db() as conn:
        resultado = criar_na_conexao(conn, d)
        conn.commit()
        return resultado


# Consulta os pedidos por filtros opcionais sem incluir telefone na listagem.
def listar(status=None, sob_medida=None, tipo=None, limite=50, deslocamento=0):
    sql = """SELECT s.id,s.nome_cliente,s.tipo_solicitacao,r.resumo,r.sob_medida,s.status,s.usuario_responsavel,s.criado_em AS data_criacao
      FROM solicitacoes s JOIN relatorios r ON r.solicitacao_id=s.id WHERE TRUE"""
    params=[]
    if status is not None: sql += " AND s.status=%s"; params.append(status)
    if sob_medida is not None: sql += " AND r.sob_medida=%s"; params.append(sob_medida)
    if tipo is not None: sql += " AND s.tipo_solicitacao=%s"; params.append(tipo)
    with get_db() as conn:
        rows = conn.execute(sql+" ORDER BY s.criado_em DESC LIMIT %s OFFSET %s",params+[limite,deslocamento]).fetchall()
        for row in rows:
            row["data_criacao"] = data_utc(row["data_criacao"])
        return rows


# Monta o detalhe com relatório, produtos vinculados e link de WhatsApp.
def _obter(conn, sid):
    s=conn.execute("""SELECT id,nome_cliente,telefone,tipo_solicitacao,status,usuario_responsavel,criado_em AS data_criacao FROM solicitacoes WHERE id=%s""",(sid,)).fetchone()
    if not s: raise AppError("Solicitação não encontrada.",404,"NAO_ENCONTRADO")
    s["data_criacao"] = data_utc(s["data_criacao"])
    r=conn.execute("""SELECT resumo,finalidade,medidas_informadas,local_instalacao,informacoes_pendentes,sob_medida,validacao_tecnica_necessaria,encaminhar_atendente FROM relatorios WHERE solicitacao_id=%s""",(sid,)).fetchone()
    produtos=conn.execute("SELECT p.id,p.nome FROM produtos p JOIN solicitacao_produto sp ON sp.produto_id=p.id WHERE sp.solicitacao_id=%s ORDER BY p.id",(sid,)).fetchall()
    r["produtos_relacionados"]=produtos
    s["relatorio"]=r
    s["produtos_interesse"]=produtos
    s["link_whatsapp"]=montar_link(s["telefone"],s["nome_cliente"],s["tipo_solicitacao"])
    return s


# Abre uma conexão e devolve o detalhe completo da solicitação.
def obter(sid):
    with get_db() as conn: return _obter(conn,sid)


# Bloqueia a linha, verifica o responsável e atualiza status e/ou sob medida.
def atualizar(sid, d, usuario):
    with get_db() as conn:
        atual=conn.execute("SELECT usuario_responsavel FROM solicitacoes WHERE id=%s FOR UPDATE",(sid,)).fetchone()
        if not atual: raise AppError("Solicitação não encontrada.",404,"NAO_ENCONTRADO")
        if usuario["perfil"] != "admin" and atual["usuario_responsavel"] not in (None,usuario["id"]):
            raise AppError("Solicitação atribuída a outro funcionário.",403,"SEM_PERMISSAO")
        if d.get("status") is not None:
            responsavel=usuario["id"] if d["status"] == "em_atendimento" else atual["usuario_responsavel"]
            conn.execute("UPDATE solicitacoes SET status=%s,usuario_responsavel=%s,atualizado_em=NOW() WHERE id=%s",(d["status"],responsavel,sid))
        if d.get("sob_medida") is not None:
            conn.execute("UPDATE relatorios SET sob_medida=%s WHERE solicitacao_id=%s",(d["sob_medida"],sid))
        resultado=_obter(conn,sid)
        conn.commit()
        return resultado
