-- Read-only Neon schema check. Run against the target schema after selecting it.
-- Returns one row per expected column with its actual type/nullability and status.
WITH esperado(tabela, coluna, tipo, anulavel) AS (
    VALUES
      ('sessoes_chat','id','uuid','NO'),
      ('sessoes_chat','token_hash','text','NO'),
      ('sessoes_chat','etapa','text','NO'),
      ('sessoes_chat','mensagens_count','integer','NO'),
      ('sessoes_chat','contexto','jsonb','NO'),
      ('sessoes_chat','triagem','jsonb','YES'),
      ('sessoes_chat','dados_contato','jsonb','YES'),
      ('sessoes_chat','consentimento_em','timestamp with time zone','YES'),
      ('sessoes_chat','aviso_versao','text','YES'),
      ('sessoes_chat','expira_em','timestamp with time zone','NO'),
      ('sessoes_chat','criado_em','timestamp with time zone','NO'),
      ('sessoes_chat','processamento_id','uuid','YES'),
      ('sessoes_chat','processamento_expira_em','timestamp with time zone','YES'),
      ('solicitacoes','sob_medida','boolean','YES'),
      ('solicitacoes','responsavel_id','bigint','YES'),
      ('solicitacoes','idempotency_key','text','YES'),
      ('solicitacoes','idempotency_digest','text','YES'),
      ('relatorios','gerado_por_ia','boolean','YES'),
      ('chat_operacoes','sessao_id','uuid','NO'),
      ('chat_operacoes','chave_hash','text','NO'),
      ('chat_operacoes','mensagem_hash','text','NO'),
      ('chat_operacoes','processamento_id','uuid','NO'),
      ('chat_operacoes','estado','text','NO'),
      ('chat_operacoes','resposta','jsonb','YES'),
      ('chat_operacoes','atualizado_em','timestamp with time zone','NO')
)
SELECT e.tabela, e.coluna, e.tipo AS tipo_esperado,
       c.data_type AS tipo_atual, e.anulavel AS anulavel_esperado,
       c.is_nullable AS anulavel_atual,
       CASE
         WHEN c.column_name IS NULL THEN 'MISSING'
         WHEN c.data_type <> e.tipo THEN 'TYPE_MISMATCH'
         WHEN c.is_nullable <> e.anulavel THEN 'NULLABILITY_MISMATCH'
         ELSE 'OK'
       END AS status
FROM esperado e
LEFT JOIN information_schema.columns c
  ON c.table_schema = current_schema()
 AND c.table_name = e.tabela
 AND c.column_name = e.coluna
ORDER BY e.tabela, e.coluna;
