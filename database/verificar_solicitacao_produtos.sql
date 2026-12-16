-- Read-only check. Run this before and after migration 007 in Neon.
SELECT current_schema() AS schema_atual,
       current_schemas(true) AS search_path_efetivo,
       to_regclass('public.solicitacao_produtos') AS tabela_publica,
       to_regclass('solicitacao_produtos') AS tabela_no_search_path;

SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name = 'solicitacao_produtos'
ORDER BY ordinal_position;

SELECT conname, contype
FROM pg_constraint c
JOIN pg_class t ON t.oid = c.conrelid
JOIN pg_namespace n ON n.oid = t.relnamespace
WHERE n.nspname = 'public'
  AND t.relname = 'solicitacao_produtos'
ORDER BY conname;
