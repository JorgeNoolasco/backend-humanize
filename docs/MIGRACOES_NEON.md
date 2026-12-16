# Migracoes manuais no Neon

## Causa identificada

O codigo do reposit?rio usa colunas e tabelas que nao aparecem no schema de producao informado:

- `sessoes_chat.processamento_expira_em` e consultada por `chat_repository._sessao` durante `POST /api/chat/sessoes/{sid}/contato`; a ausencia provoca SQLSTATE 42703 antes da validacao da etapa.
- `sessoes_chat.processamento_id` e usada para reservar, concluir e invalidar o processamento concorrente das mensagens.
- `relatorios.gerado_por_ia` e escrita ao criar a solicitacao e lida no detalhe do painel.
- `chat_operacoes` e usada nas consultas de idempotencia das mensagens.

As migrations 003 e 004 definem parte desse schema. Se ja constarem como aplicadas no controle de migrations, mas as colunas/tabela estiverem ausentes, `006_reparar_schema_chat.sql` repara a divergencia sem apagar dados.

## Ordem de aplicacao

1. Confirme que o alvo e o banco/schema correto e tenha um backup recente.
2. Execute o conteudo de `database/migrations/006_reparar_schema_chat.sql` manualmente no SQL Editor do Neon dentro de uma transacao (`BEGIN;` antes e `COMMIT;` depois).
3. Execute `database/verificar_schema_neon.sql`. Todas as linhas devem retornar `OK`.
4. Confirme a conectividade e o fluxo usando um ambiente de teste antes do deploy da API.

A migration e incremental e idempotente: usa `ADD COLUMN IF NOT EXISTS` e `CREATE TABLE IF NOT EXISTS`. O runner `python -m scripts.migrar_banco` aplica cada migration em uma transacao; este guia nao executa alteracoes no Neon.

## Rollback e seguranca dos dados

A migration so adiciona colunas e a tabela de operacoes temporarias. Nao ha rollback automatico porque remover esses objetos pode interromper o backend e nao e necessario para preservar os dados. Se houver divergencia, interrompa o deploy, mantenha as estruturas aditivas e corrija a causa antes de qualquer remocao. Nao use `DROP TABLE` ou `TRUNCATE`.

`solicitacoes.sob_medida` e criada como `BOOLEAN` anulavel em `001_upgrade.sql`, portanto representa `true`, `false` e `null` sem migration adicional quando o schema segue as migrations do repositorio.


## Reparar vinculos de produtos das solicitacoes

O Runtime Log `42P01` localizado em `solicitacoes_repository.criar` aponta para
`solicitacao_produtos`: o `INSERT` e a consulta de detalhe (`obter`) usam essa
tabela. Ela nao consta na lista de relacoes existente em `public`. A migration
`002_solicitacao_produtos.sql` ja deveria cria-la, mas no banco alvo a migration
esta pendente ou a tabela foi removida. A migration numerada
`007_reparar_solicitacao_produtos.sql` recria a relacao, restaura vinculos que
consegue reconstruir dos relatorios existentes, e aplica RLS/revogacao de acesso.
Ela nao exclui linhas existentes e pode ser reaplicada.

Antes, rode `database/verificar_solicitacao_produtos.sql`. Confira se `public`
aparece no `search_path_efetivo` e se `tabela_publica` e `tabela_no_search_path`
retornam `solicitacao_produtos`. No Neon SQL Editor, selecione o schema `public`
ou use `SET LOCAL search_path TO public` na mesma transacao antes do conteudo da
migration. Em seguida, execute o arquivo `007` dentro de `BEGIN`/`COMMIT` e rode
a verificacao novamente. O SQL do repository permanece sem qualificacao de schema
como as demais tabelas; o runtime precisa resolver `public` no `search_path`.
