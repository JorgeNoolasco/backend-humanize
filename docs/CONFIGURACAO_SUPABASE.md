# Supabase: conexão, RLS e papel da aplicação

Este repositório não cria projetos Supabase nem guarda credenciais. Use bancos separados para Development, Preview e Production. Em **Connect** no Supabase copie a URL do pooler compartilhado em modo transação para `DATABASE_URL`. Use URL direta ou pooler em modo sessão para `DATABASE_URL_UNPOOLED` e migrations. O modo direto pode precisar de IPv6 ou add-on IPv4. Psycopg não usa prepared statements automáticos e o timeout é local à transação. Referências: [conexões](https://supabase.com/docs/guides/database/connecting-to-postgres), [prepared statements](https://supabase.com/kb/troubleshooting/disabling-prepared-statements-qL8lEL).

Em Database Settings baixe a CA do projeto e configure `sslmode=verify-full` e `sslrootcert` apontando para um certificado disponível no ambiente; confirme hostname, CA e conectividade em cada ambiente. `verify-ca` é aceito pelo backend, mas não verifica hostname. Configure SSL enforcement quando apropriado, respeitando o impacto de reiniciar conexões. Veja [SSL Supabase](https://supabase.com/docs/guides/platform/ssl-enforcement). Não publique URL, senha ou chave de serviço. A chave de API do Supabase não é senha PostgreSQL.

## Migrações e papel de menor privilégio

1. Faça backup testado e use conexão direta ou session pooler, com papel autorizado a executar DDL. Configure `DATABASE_URL_UNPOOLED` para essa conexão apenas no ambiente de manutenção e rode `python -m scripts.migrar_banco`. Não use a credencial de migração na aplicação.
2. Em um `psql` autenticado como proprietário/migrador, crie um usuário dedicado sem privilégios de administração nem filiação a outros papéis. Escolha e guarde a senha fora do arquivo; por exemplo, use o comando interativo `\password` do psql:

```sql
CREATE ROLE humanize_app LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
-- Em psql: \password humanize_app
SET humanize.app_role = 'humanize_app';
-- Em psql: \i database/configurar_papel_aplicacao.sql
```

3. Execute `database/configurar_papel_aplicacao.sql` **na mesma sessão** após o `SET`. O script verifica que o papel não possui privilégios de administração, membros nem propriedade das tabelas, habilita políticas RLS específicas ao papel e fornece grants das operações usadas pelo backend. `schema_migrations` permanece inacessível ao papel. O script não cria senha e não deve ser incluído em uma migration automática. Teste os grants do seu projeto: o papel enxerga dados necessários ao backend; a autorização por funcionário é responsabilidade da API. Não use o proprietário nem um papel com BYPASSRLS como credencial de execução permanente.
4. Configure a senha e URL do pooler para esse papel em `DATABASE_URL`; configure credencial de migração somente no processo administrativo. Verifique que `anon`, `authenticated` e `PUBLIC` não têm acesso às tabelas privadas pela Data API, incluindo views e funções existentes do projeto. Não habilite Supabase Auth como substituto do JWT atual. Os testes locais não validam as permissões reais do seu projeto hospedado.

## Limpeza física

A solução escolhida é Supabase Cron (`pg_cron`) a cada cinco minutos, se disponível e permitido no projeto/plano. Habilite a extensão e execute `database/configurar_limpeza_supabase.sql` como papel autorizado. Ajuste `public` no SQL se a aplicação estiver em outro schema; verifique que o papel que executa o job tem DELETE e políticas RLS necessárias. O job nomeado é substituído quando configurado novamente. Veja [Supabase Cron](https://supabase.com/docs/guides/cron) e monitore `cron.job` e `cron.job_run_details`.

Com TTL padrão de 30 minutos, execução pontual a cada 5 minutos e sem falhas, o contexto permanece até cerca de 35 minutos; a expiração lógica impede acesso logo ao fim do TTL. Atrasos, falhas e indisponibilidade podem estender a retenção indefinidamente: configure alertas e verifique a execução efetiva. `chat_operacoes` é apagada por cascata com a sessão. Os rate limits ficam até cerca de 2h05 após a janela (mais atrasos). O agendamento **não foi instalado neste ambiente** e é condição antes de usar dados reais. Vercel Cron não foi configurado automaticamente; no plano Hobby sua frequência diária pode não atender esse objetivo. O endpoint HTTP de limpeza continua exigindo `CRON_SECRET` se for usado como alternativa.
