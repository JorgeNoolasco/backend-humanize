-- A API usa conexão SQL autorizada; usuários anônimos da Data API não devem
-- poder ler tabelas internas mesmo que existam privilégios padrão no projeto.
-- Indica a origem do relatório quando essa informação é conhecida.
ALTER TABLE relatorios ADD COLUMN IF NOT EXISTS gerado_por_ia BOOLEAN;
-- Aplica RLS e revoga privilégios usando os papéis que existirem no servidor.
DO $$
DECLARE tabela TEXT; papel TEXT;
BEGIN
  FOREACH tabela IN ARRAY ARRAY['usuarios','aplicacoes','categorias','produtos',
    'produto_aplicacoes','solicitacoes','mensagens','relatorios','sessoes_chat',
    'rate_limits','solicitacao_produtos','schema_migrations'] LOOP
    -- Ativa RLS para impedir acesso sem políticas aplicáveis.
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tabela);
    -- Remove privilégios concedidos ao papel público.
    EXECUTE format('REVOKE ALL ON TABLE %I FROM PUBLIC', tabela);
    FOREACH papel IN ARRAY ARRAY['anon','authenticated'] LOOP
      -- Só tenta revogar os papéis da Data API quando eles existem.
      IF to_regrole(papel) IS NOT NULL THEN
        EXECUTE format('REVOKE ALL ON TABLE %I FROM %I', tabela, papel);
      END IF;
    END LOOP;
  END LOOP;
END $$;
