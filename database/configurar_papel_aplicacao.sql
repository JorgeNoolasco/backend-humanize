-- Execute após migrations, pelo proprietário das tabelas, em conexão direta/sessão.
-- Primeiro defina, na MESMA sessão: SET humanize.app_role = 'nome_do_papel';
-- O papel LOGIN deve existir, ser dedicado, NÃO ser owner/superuser/BYPASSRLS.
-- Não coloque senhas neste arquivo. O PostgreSQL aplica políticas por papel;
-- a autorização de cada funcionário continua sendo feita pelo backend.
DO $$
-- Obtém o papel de execução definido pelo operador na sessão atual.
DECLARE papel TEXT := current_setting('humanize.app_role', true); tabela TEXT; sequencia TEXT;
BEGIN
 -- Rejeita papéis ausentes, administrativos ou capazes de ignorar RLS.
 IF papel IS NULL OR papel = '' OR NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname=papel AND rolcanlogin AND NOT rolsuper AND NOT rolbypassrls AND NOT rolinherit AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) THEN
  RAISE EXCEPTION 'Configure humanize.app_role com um papel LOGIN, NOINHERIT, NOSUPERUSER e NOBYPASSRLS existente';
 END IF;
 -- Impede que o papel herde ou assuma privilégios de outros papéis.
 IF EXISTS (SELECT 1 FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=papel)) THEN
  RAISE EXCEPTION 'Papel da aplicação não pode ser membro de outros papéis';
 END IF;
 -- O papel de execução não deve ser proprietário das tabelas da aplicação.
 IF EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_roles r ON r.oid=c.relowner WHERE n.nspname=current_schema() AND c.relname IN ('usuarios','categorias','aplicacoes','produtos','produto_aplicacoes','solicitacoes','relatorios','mensagens','sessoes_chat','rate_limits','solicitacao_produtos','chat_operacoes') AND r.rolname=papel) THEN
  RAISE EXCEPTION 'Papel da aplicação não pode ser proprietário das tabelas';
 END IF;
 -- Permite localizar os objetos do schema sem conceder privilégios de criação.
 EXECUTE format('GRANT USAGE ON SCHEMA %I TO %I',current_schema(),papel);
 -- Cria políticas RLS específicas e concede somente os acessos previstos abaixo.
 FOREACH tabela IN ARRAY ARRAY['usuarios','categorias','aplicacoes','produtos','produto_aplicacoes','solicitacoes','relatorios','mensagens','sessoes_chat','rate_limits','solicitacao_produtos','chat_operacoes'] LOOP
  EXECUTE format('REVOKE ALL ON TABLE %I FROM %I',tabela,papel);
  EXECUTE format('DROP POLICY IF EXISTS humanize_backend ON %I',tabela);
  EXECUTE format('CREATE POLICY humanize_backend ON %I FOR ALL TO %I USING (true) WITH CHECK (true)',tabela,papel);
 END LOOP;
 FOREACH tabela IN ARRAY ARRAY['usuarios','categorias','aplicacoes','produtos','produto_aplicacoes','solicitacoes','relatorios','mensagens','sessoes_chat','rate_limits','solicitacao_produtos','chat_operacoes'] LOOP
  -- Concede leitura nas tabelas necessárias ao backend.
  EXECUTE format('GRANT SELECT ON TABLE %I TO %I',tabela,papel);
 END LOOP;
 FOREACH tabela IN ARRAY ARRAY['usuarios','categorias','produtos','produto_aplicacoes','solicitacoes','relatorios','mensagens','sessoes_chat','rate_limits','solicitacao_produtos','chat_operacoes'] LOOP
  -- Concede inserção apenas nas tabelas listadas pelo laço.
  EXECUTE format('GRANT INSERT ON TABLE %I TO %I',tabela,papel);
 END LOOP;
 FOREACH tabela IN ARRAY ARRAY['produtos','solicitacoes','sessoes_chat','rate_limits','chat_operacoes'] LOOP
  -- Concede atualização apenas nas tabelas listadas pelo laço.
  EXECUTE format('GRANT UPDATE ON TABLE %I TO %I',tabela,papel);
 END LOOP;
 FOREACH tabela IN ARRAY ARRAY['produto_aplicacoes','sessoes_chat','rate_limits','chat_operacoes'] LOOP
  -- Concede exclusão apenas para vínculos e dados temporários.
  EXECUTE format('GRANT DELETE ON TABLE %I TO %I',tabela,papel);
 END LOOP;
 FOREACH tabela IN ARRAY ARRAY['usuarios','categorias','produtos','solicitacoes','relatorios','mensagens'] LOOP
  -- Localiza a sequência do identificador para conceder o uso necessário.
  sequencia := pg_get_serial_sequence(format('%I.%I',current_schema(),tabela),'id');
  IF sequencia IS NOT NULL THEN EXECUTE format('GRANT USAGE ON SEQUENCE %s TO %I',sequencia,papel); END IF;
 END LOOP;
END $$;
