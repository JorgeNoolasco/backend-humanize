# Deploy na Vercel e PostgreSQL

## Preparação

1. Faça backup do banco e revise o relatório de correções e os riscos antes de liberar dados reais. Conecte o repositório ao GitHub e importe-o na Vercel, escolhendo a raiz do backend. A Vercel detecta `main.py` com `app` FastAPI: https://vercel.com/docs/frameworks/backend/fastapi .
2. Escolha um plano compatível com uso comercial; confirme limites de função e duração: https://vercel.com/docs/functions/limitations . Ajuste o timeout e número de tentativas de IA à duração efetiva (até duas chamadas HTTP de 20 s por padrão, além de consultas). `vercel.json` fixa `maxDuration=60` em `main.py`. O orçamento total das tentativas HTTP é limitado a 45 segundos; DNS, banco e demais etapas ainda consomem tempo e devem ser medidos no plano real.
3. Crie ou conecte o projeto PostgreSQL no Supabase. No painel **Connect**, copie a URL do pooler compartilhado em modo transação para `DATABASE_URL`; configure uma URL direta para `DATABASE_URL_UNPOOLED`, ou pooler em modo sessão quando a rede local não oferecer IPv6. Não use modo transação para migrations. Use projetos ou bancos separados para Preview/Development e Production. Verifique o usuário da URL e codifique caracteres especiais na senha.
4. Configure os valores de `.env.example` em cada ambiente da Vercel: `APP_ENV=production` ou `preview`, segredo JWT aleatório com ao menos 32 caracteres, URLs do respectivo banco, `DEBUG=false`, CORS apenas do domínio do front-end. Mantenha `AI_ENABLED=false` até concluir revisão de privacidade. Para restringir documentação, defina `DOCS_ENABLED=false`. Segredos não usam prefixo público. Habilite a exposição de variáveis de sistema da Vercel: o backend usa `VERCEL_ENV` acima de `APP_ENV`; se `VERCEL=1` e `VERCEL_ENV` estiver ausente, a inicialização falha. Verifique efetivamente essas variáveis no deployment. Se a plataforma não fornecer nenhum sinal de ambiente, o processo não consegue inferir sozinho que está em produção: mantenha APP_ENV seguro e habilite a exposição das variáveis de sistema.
5. No PowerShell, com variáveis de ambiente apontadas para o banco correto, execute uma vez `python -m scripts.migrar_banco` e `python -m scripts.criar_admin`. O script de migração controla versões e executa o schema base idempotente, sem apagar dados históricos. As migrations associam produtos, habilitam RLS, revogam acesso a PUBLIC/anon/authenticated e criam reservas do chat. Configure papel dedicado e políticas conforme `CONFIGURACAO_SUPABASE.md`; não use o proprietário nem BYPASSRLS no backend. Não use chave anon/service-role de API como senha PostgreSQL. Não execute seed fictício em produção.
6. O catálogo real da ECOCAIXAS está em `database/catalogo.sql` (3 categorias, 4 aplicações e 20 produtos). Depois das migrations, aplique-o no mesmo banco usando uma conexão direta de manutenção (o SQL inclui `ALTER TABLE`): `psql "$env:DATABASE_URL_UNPOOLED" -v ON_ERROR_STOP=1 -f database/catalogo.sql`. Não execute `database/seed.sql` nesse banco: ele cria dados fictícios. O SQL pode ser reaplicado sem duplicar registros, mas atualiza os campos dos 20 produtos conforme o arquivo e substitui as associações desses produtos com aplicações; preserve uma cópia do arquivo se houver alterações manuais a manter. O estado ativo/oculto dos produtos existentes é preservado.
7. Faça deploy, consulte `/api/health`, teste login, catálogo e detalhe autorizado, e só então configure o domínio do front-end no CORS. Verifique o fluxo completo usando dados de teste e um banco separado. Deploy e banco Supabase não foram criados nem testados nesta implementação.

## Conexão e TLS do Supabase

A aplicação usa Psycopg sem prepared statements automáticos (`prepare_threshold=None`) e aplica o timeout com escopo de transação. Confirme se o pooler aceita os parâmetros do projeto e teste o fluxo real; não há verificação remota nesta entrega. Orientações oficiais: [conexão ao PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres), [prepared statements](https://supabase.com/kb/troubleshooting/disabling-prepared-statements-qL8lEL) e [TLS](https://supabase.com/docs/guides/platform/ssl-enforcement).

Baixe o certificado CA do projeto no painel Supabase e instale-o como CA confiável no ambiente ou indique `sslrootcert` na URL. Prefira `sslmode=verify-full`, que também valida o hostname. `sslmode=require` não verifica a identidade do servidor e não passa na validação de Production/Preview deste backend. Configure TLS no trajeto do pooler ao banco conforme as opções do Supabase, e teste as duas URLs separadamente. Certificados de CA não são senhas; URLs e credenciais devem permanecer em variáveis privadas. A conectividade direta pode exigir IPv6 ou opção IPv4 do Supabase; pooler de sessão é alternativa para migrations em redes IPv4, conforme documentação.

As migrações de RLS protegem tabelas da Data API sem criar políticas públicas. Revise as permissões reais do projeto, outras views/funções e a conta usada pelo backend. A RLS não protege contra credenciais do proprietário vazadas, usuários BYPASSRLS nem dados enviados externamente.

## IA

Posteriormente, configure `AI_API_BASE_URL` ou `AI_API_URL` (URL completa tem precedência), `AI_API_KEY`, `AI_MODEL` e parâmetros compatíveis com o provedor. Exige HTTPS, hostname em `AI_ALLOWED_HOSTS`, sem redirecionamento e bloqueia IPs não públicos na resolução inicial. A checagem de DNS não elimina DNS rebinding; use controle de saída e allowlist quando disponível. A interface é Chat Completions; veja documentação oficial do provedor antes de definir o endpoint e modelo. Confira retenção e treinamento nas condições contratuais. O filtro é heurístico e não garante remoção de todos os identificadores; exige avaliação antes de habilitar `AI_ENABLED=true`.

## Limpeza e rollback

Sessões são recusadas após TTL; a exclusão física escolhida usa Supabase Cron a cada cinco minutos conforme `CONFIGURACAO_SUPABASE.md`. A configuração precisa ser aplicada e monitorada no projeto; ainda não foi instalada. Alternativamente execute `python -m scripts.limpar_sessoes` ou agende `GET /api/internal/limpar-sessoes` com `Authorization: Bearer <CRON_SECRET>`. O endpoint retorna 404 se segredo ausente ou incorreto. Configure uma agenda protegida compatível com o plano, e monitore falhas: https://vercel.com/docs/cron-jobs . Nenhum cron é instalado automaticamente. No Hobby a frequência pode ser insuficiente para o prazo de retenção; confirme antes de uso. Dados expirados persistem até a limpeza.

Para rollback de código use o deployment anterior da Vercel, após confirmar que é compatível com o banco atualizado. A migração é aditiva, mas não há downgrade automático: restaure backup testado ou prepare migração reversa revisada, preservando dados recebidos depois do backup. Não execute DROP em produção como rollback automático.

## Identificação de IP e privacidade

Por padrão usa-se o IP diretamente observado, que pode ser um proxy compartilhado. `TRUST_VERCEL_FORWARDED_IP=true` apenas é considerado com `VERCEL=1` e aceita um único endereço IP válido do `X-Forwarded-For`. Ative apenas depois de confirmar que toda requisição chega diretamente pela Vercel e que não há trusted proxy externo capaz de fornecer esse cabeçalho. A Vercel documenta a sobrescrita do cabeçalho e a exceção para proxy confiável: https://vercel.com/docs/headers/request-headers . Monitore falsos positivos e abuso. O filtro de privacidade é conservador e falível; revisar catálogo, respostas, política do provedor e tratamento jurídico antes de ativar IA.


## Diagnóstico de falha na inicialização

Se os logs mostrarem que `Settings` rejeitou a configuração, confira em **Settings → Environment Variables** as variáveis disponíveis para **Production** ou **Preview**: `JWT_SECRET` com pelo menos 32 caracteres e `DATABASE_URL` com `sslmode=verify-full` ou `verify-ca` uma única vez. `DEBUG` deve ser `false`. A Vercel fornece `VERCEL` e `VERCEL_ENV` quando o acesso às variáveis de sistema está habilitado. Após alterar variáveis, crie um novo deployment: o deployment anterior mantém a configuração antiga.

O erro de inicialização informa os nomes das configurações incorretas sem mostrar seus valores. Não copie senhas, URLs de conexão nem tokens para issues ou logs. `/api/health` não consulta o banco, mas a aplicação exige a configuração segura antes de registrar qualquer rota. Para validar a conexão de fato, use `/api/health/ready` com autenticação. A URL de produção precisa da CA correta acessível à função para que o libpq verifique o certificado; a mera presença de `sslmode=verify-full` não confirma conectividade ou confiança no certificado. Revise o caminho `sslrootcert`, o empacotamento da CA e o certificado efetivamente apresentado pelo host do pooler.


## Verificacao do schema e fluxo do chat

Mantenha `CHAT_CONTACT_STAGE=before_ai` para coletar contato antes da IA (padrao no `.env.example`). `CHAT_EARLY_HANDOFF_ENABLED` controla somente a triagem/transferencia antecipada. A sessao inicia em `aviso_privacidade`; o frontend precisa chamar `POST /api/chat/sessoes/{sid}/consentimento` com `X-Session-Token` antes do contato.

Antes de apontar a API para um banco atualizado, siga `docs/MIGRACOES_NEON.md` e execute `database/verificar_schema_neon.sql` manualmente no schema correto. Nao execute migrations no banco de producao sem janela e backup aprovados.


## Rate limit de solicitacoes publicas

Configure os limites por ambiente com `SOLICITACAO_RATE_LIMIT_DEVELOPMENT_PER_HOUR`,
`SOLICITACAO_RATE_LIMIT_PREVIEW_PER_HOUR` e
`SOLICITACAO_RATE_LIMIT_PRODUCTION_PER_HOUR`. Padroes: 100, 20 e 20 por IP/hora.
A variavel legada `SOLICITACAO_RATE_LIMIT_PER_HOUR` continua aceita como fallback;
remova-a ao migrar para os valores por ambiente. Reenvios idempotentes nao contam
como novas solicitacoes; chaves invalidas sao rejeitadas antes do contador.

Na Vercel, `X-Vercel-Forwarded-For` e preferido (com fallback para `X-Forwarded-For`); ambos sao cabecalhos da plataforma com o IP publico
do cliente quando o trafego chega diretamente a ela. O backend so o usa com
`TRUST_VERCEL_FORWARDED_IP=true` e `VERCEL=1`; configure isso somente se nao houver
proxy intermediario nao confiavel. Valores com multiplos IPs ou invalidos sao
ignorados em favor do peer ASGI. Se existir proxy sobre a Vercel, o limite pode
agrupar clientes pelo IP observado pela Vercel; um proxy confiavel configurado
na plataforma e necessario para recuperar outro IP de origem. Ao exceder o limite,
a API preserva o envelope `erro` e envia `Retry-After` com segundos ate a hora seguinte.
