-- Execute manualmente com privilégios para Supabase Cron/pg_cron, após habilitar
-- a extensão no projeto. Não é executado automaticamente na inicialização.
-- O nome torna a configuração idempotente no pg_cron com named jobs.
-- Agenda a limpeza periódica; o conteúdo do comando é executado pelo pg_cron.
SELECT cron.schedule('humanize-limpeza', '*/5 * * * *',
 $job$DELETE FROM public.sessoes_chat WHERE expira_em <= now();
 DELETE FROM public.rate_limits WHERE janela < now() - interval '2 hours';$job$);
-- Monitore cron.job e cron.job_run_details; retente falhas operacionais.
