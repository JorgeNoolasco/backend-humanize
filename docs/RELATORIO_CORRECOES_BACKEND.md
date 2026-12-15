# Relatório de correções do backend

Data: 14/12/2026. Base: repositório fornecido e relatório `relatorio-para-o-back.md.pdf`. O relatório de origem apresenta sugestões, não decisões; o pedido do usuário definiu o comportamento prioritário. Não foi encontrado `assets/dados/catalogo.json`, front-end, contrato adicional ou diagramas no repositório disponível. Não se pode inferir o formato real do catálogo nem validar o cliente existente.

**Resultado em 14/12:** implementação parcial; o resultado original dos testes está preservado abaixo. Em 15/12 foram adicionados testes com PostgreSQL local; veja o adendo. Não houve acesso autenticado à Vercel/Supabase ou provedor de IA. Não há evidência suficiente para declarar produção pronta. Status abaixo descreve código disponível, não comprova funcionamento em infraestrutura real.

| # | Problema e mudança / arquivos principais | Teste e status / pendência |
|---|---|---|
| 01 | Linhas em tupla; `src/config/db.py` usa `dict_row`, conexão por operação, timeout e transação Psycopg. | **Parcialmente corrigido:** falta testar conexão real, login e consultas em PostgreSQL. |
| 02 | JSONB sem adaptação; `src/repositories/admin_repository.py`, `src/repositories/solicitacoes_repository.py`, `src/routes/chat_routes.py` usam `Jsonb`. | **Parcialmente corrigido:** gravação e leitura reais pendentes. |
| 03 | Catálogo incompleto; migração `001_upgrade.sql`, repositório e rotas adicionam slugs, campos, filtros, ordenação, detalhe e comparação restrita. | **Parcialmente corrigido:** teste de comparação com repositório simulado passou; falta banco real e conferir tipos reais. |
| 04 | Dados de demonstração; seed identificado como fictício e importador transacional por slug em `scripts/importar_catalogo.py`. | **Pendente de arquivo externo:** catálogo real e formato ausentes; idempotência não exercitada no banco. |
| 05 | Triagem não persistida; `solicitacoes_repository.py` grava relatório e solicitação na mesma transação, lendo triagem somente da sessão. | **Parcialmente corrigido:** rollback e integridade ainda não testados em PostgreSQL. |
| 06 | Mensagem obrigatória artificial; validator e repositório aceitam mensagem opcional e usam resumo ou mensagem padrão humana. | **Parcialmente corrigido:** integração transacional pendente. |
| 07 | Sem estados de análise; `chat_routes.py` controla consentimento, coleta, conversa, análise e contato; limite e encaminhamento antecipado configuráveis. | **Parcialmente corrigido:** testes de máquina de estados e concorrência em PostgreSQL pendentes; transição antecipada exige encaminhamento, resumo, necessidade e zero pendências. |
| 08 | Resposta JSON frágil; `ia_service.py` valida Pydantic, cerca Markdown, timeout, respostas inválidas e tentativa limitada. | **Parcialmente corrigido:** teste simulado de JSON e timeout passou; falta provedor real. |
| 09 | Limite por IP em memória; `sessoes_chat` usa UUID, hash de token, TTL, contagem e lock; `rate_limits` compartilhado. | **Parcialmente corrigido:** concorrência e isolamento requerem testes de banco; sem proxy confiável, IP direto pode agregar clientes atrás da infraestrutura. |
| 10 | Falta slug de produto; `chat_routes.py` valida produto e aplicação ativos no banco. | **Parcialmente corrigido:** teste integrado com catálogo real pendente. |
| 11 | Consentimento false aceito; `solicitacao_validator.py` exige `StrictBool` true e grava data/versão. | **Parcialmente corrigido:** testes de validação passaram; verificação de persistência depende do banco. |
| 12 | Formulário sem limites; `solicitacoes_routes.py`, `limite_chat.py` e repositório usam limite persistente, tamanho máximo e chave de idempotência. | **Parcialmente corrigido:** teste de tamanho passou; duplicação, spam distribuído e concorrência não exercitados com banco. Limitação por IP não equivale a proteção antibot completa. |
| 13 | Sem atualização; migração e PATCH adicionam responsável, sob medida e status com autenticação. | **Parcialmente corrigido:** testes de chave estrangeira, concorrência e persistência pendentes. |
| 14 | Sem WhatsApp no detalhe; `whatsapp_service.py` normaliza e codifica mensagem opcional, serviço da empresa separado. | **Parcialmente corrigido:** testes unitários de normalização passaram; detalhe real pendente. |
| 15 | Dados de usuário ausentes; `auth_routes.py` oferece `/eu` e `/me`, e `autenticar.py` consulta usuário ativo em cada requisição. | **Parcialmente corrigido:** verificação real de desativação no PostgreSQL pendente. |
| 16 | Lista expunha telefone; `solicitacoes_repository.py` seleciona apenas campos administrativos necessários. | **Parcialmente corrigido:** inspeção do SQL; teste integrado pendente. |
| 17 | Status `aguardando_cliente`; preservado no schema e validator, mapeamento visual documentado. | **Parcialmente corrigido:** atualização em banco não testada. |
| 18 | Gestão incompleta; GET/POST/PUT/PATCH em `admin_routes.py`, com campos de catálogo, aplicações e ocultação. | **Parcialmente corrigido:** bloqueio de funcionário testado por dependência simulada; gravação real e relações pendentes. |
| 19 | Sob medida da IA misturado com decisão humana; triagem fica em JSON, coluna administrativa somente no PATCH. | **Parcialmente corrigido:** transação e autorização reais pendentes. |
| 20 | Repositório e artefatos locais; `.gitignore`, `.env.example`, scripts, docs, testes, dependências e remoção do índice dos `.pyc` e `.coverage`. | **Parcialmente corrigido:** onze testes executados; cobertura obrigatória de integração permanece incompleta. |
| 21 | Segredos padrão, debug e acesso por JWT sem consulta; `env.py`, `security.py`, `autenticar.py`, CORS e headers fortalecidos. | **Parcialmente corrigido:** testes locais de configuração passaram; falta avaliação completa de segurança, infraestrutura e filtragem de dados. Não declarar pronto para publicação. |

## Decisões E1, E2, E3

E1: contexto fica em tabela lógica com TTL, excluído após criação ou por limpeza agendada, não na tabela `mensagens`; dados históricos existentes não são apagados. TTL impede acesso mas não faz exclusão física automática: configurar e monitorar limpeza é obrigatório. E2: nenhum login de cliente, perfil ou solicitação de CPF. E3: serviço da empresa é opcional por configuração; nenhum envio automático de dados.

## Arquitetura, banco e contratos

FastAPI exportada em `main.py`; PostgreSQL com conexão fechada por operação e pooling no provedor, migração aditiva versionada e scripts independentes. A migração acrescenta slugs, JSONB, colunas administrativas, `sessoes_chat`, `rate_limits`, índices e `schema_migrations`. O código não executa migrations em inicialização. Novas rotas, etapas, quebras de contrato e idempotência estão em `CONTRATO_API.md` e `INTEGRACAO_FRONTEND.md`. Configuração e rollback da Vercel/Supabase estão em `DEPLOY_VERCEL.md`. Não se confirmou deploy, banco Supabase ou integração externa.

## Privacidade e riscos residuais

O filtro mascara dados conhecidos, e-mails, telefones e padrões numéricos, e recusa alguns contextos sensíveis; ele não compreende todos os nomes, endereços, credenciais ou dados pessoais não estruturados. Não garante que somente dados técnicos cheguem ao provedor. Assim, IA deve permanecer desativada até revisão e testes adicionais, inclusive com payloads capturados. O catálogo é entrada não confiável e prompt injection não é completamente eliminável. A consulta DNS prévia não fixa o endereço usado pela conexão; DNS rebinding ainda requer controle de rede. A responsabilidade de retenção/treinamento do provedor depende de contrato. Não se declara conformidade integral com LGPD.

A limitação usa o IP direto observado, que pode representar um proxy compartilhado na Vercel; requer ajuste após verificar uma fonte de IP confiável, testes de compartilhamento e controles adicionais contra abuso distribuído. O filtro não resolve segurança de saída em todos os casos. O horário de limpeza depende do agendador. A importação depende do formato não fornecido. Alguns tratamentos de conflito/integridade no banco ainda podem retornar 500 genérico. O alerta de privacidade é um texto inicial e precisa de aprovação jurídica e de produto. Não existem testes reais de migração, JSONB, transação, isolamento, rollback, carga, autenticação com banco, fluxo de sessão ou deploy.

## Resultados reais

Com `.venv` local e `DEBUG=false`, `python -m pytest -q`: **11 testes passaram e 2 foram ignorados** por falta de banco de teste, com um aviso de depreciação do TestClient. Cobertos: saúde, rota legada, consentimento estrito, filtragem de exemplos, dimensões, WhatsApp, configuração de produção, comparação simulada, payload grande, JSON/timeout de IA simulado, dados conhecidos no prompt e permissão de admin simulada e importação dos módulos. Esses testes não substituem os testes de PostgreSQL ou uma auditoria de segurança. O comando `python -m compileall` foi executado; a aplicação e OpenAPI foram importadas localmente. Os dois testes PostgreSQL exigem `TEST_DATABASE_URL` de banco exclusivo cujo nome termine em `_test` e `HUMANIZE_TEST_DATABASE=1`; criam e removem um schema próprio. Nenhuma credencial externa foi usada.


## Adendo — painel de atendimento em 15/12/2026

O contrato do detalhe, contagem, múltiplos produtos, autenticação e atualização do painel foi implementado conforme `CONTRATO_API.md`. A migração 002 cria vínculo relacional e recupera slugs únicos de relatórios legados; a 003 acrescenta origem de IA (null para legado desconhecido), habilita RLS e remove grants públicos/anon/authenticated para tabelas do backend. A configuração do Psycopg foi adaptada para o pooler transacional do Supabase. O filtro é aplicado à triagem novamente imediatamente antes de persistir e os produtos são revalidados; o histórico de conversa não passa a ser permanente.

Resultados de 15/12: **17 testes passaram** em PostgreSQL 17 local isolado, com um aviso de depreciação do TestClient. Foi executado o fluxo de sessão, consentimento, coleta, IA HTTP simulada com captura de payload, validação de produtos ativos e múltiplos, relatório, login, detalhe, contagem, atualização e WhatsApp. Foram verificadas ausência de dados conhecidos na captura, nova filtragem do relatório, exclusão de contexto, transação em erro de triagem, RLS habilitada, associação de relatório legado e reaplicação do script de migrations local. Não houve conexão ao Supabase, teste de políticas reais de papéis anon/authenticated, deploy na Vercel, IA real ou teste contra o catálogo e front-end da equipe. A imagem citada no pedido não foi disponibilizada; o JSON do pedido foi a referência funcional. Permanecem pendentes as demais validações listadas no relatório original e revisão de segurança/privacidade antes da produção.


## Adendo — auditoria V2 (15/12/2026)

O quadro anterior preserva os 21 pontos e suas pendências; este adendo registra mudanças posteriores. Em 15/12 foi recebido e incluído `database/catalogo.sql` (3 categorias, 4 aplicações e 20 produtos); sua aplicação e validação no banco de destino continuam pendentes. As rotas HTTP foram reunidas em `src/routes.py`; o chat agora usa `chat_controller`, `chat_service` e `chat_repository`. A migration 004 acrescenta reservas, prazo e respostas idempotentes. A chamada HTTP é feita fora da conexão; uma reserva expirada pode ser recuperada e a resposta de uma tentativa anterior não é aplicada. O contato da sessão é usado como fonte de verdade e alterações exigem `PUT` explícito. Revalidação de dados técnicos e catálogo foi reforçada, mas a filtragem continua heurística e falível.

O repositório inclui configuração SQL de papel dedicado e políticas RLS, script de Supabase Cron a cada cinco minutos, `vercel.json`, exclusões em `.vercelignore`, detecção de `VERCEL_ENV` e allowlist HTTPS para IA. **Esses arquivos são preparação local:** cron e permissões não foram aplicados ao Supabase, os limites reais e a implantação na Vercel não foram verificados, e não há credenciais de Grok; o catálogo está no arquivo SQL local, ainda não aplicado ao banco de destino. O acesso a IP encaminhado é opt-in e depende da topologia confiável documentada. A verificação local de dependências obteve wheels para manylinux/Python 3.13, mas não houve execução em Linux/WSL ou na Vercel.

No PostgreSQL 17 local isolado foram exercitados migrations, JSONB, concorrência, reserva interrompida, idempotência, oito mensagens, expiração e limpeza, reuso e divergência de contato, papel RLS, login e rate limit, importação idempotente com dados fictícios, painel, múltiplos produtos e WhatsApp. Na suíte final, 27 testes passaram e um aviso de depreciação do TestClient foi emitido; não houve testes ignorados nessa execução com PostgreSQL local. Migrations foram executadas duas vezes, e a resolução de wheels para manylinux/Python 3.13 foi verificada sem execução Linux. O teste de papel não substitui a verificação dos papéis e políticas efetivas do projeto Supabase. O filtro e a checagem DNS não eliminam todos os riscos de PII ou DNS rebinding. Não se considera o sistema pronto para produção até a revisão de privacidade, agendamento ativo e validações externas.


### Situação por ponto após a auditoria V2

“Local” abaixo indica PostgreSQL 17 isolado e/ou doubles; não representa validação do Supabase, da Vercel ou do front-end. Os pontos ainda precisam de testes externos e revisão de segurança antes de produção.

| Ponto | Implementação e evidência local | Pendência |
|---|---|---|
| 01 | dict_row e conexões curtas; retorno de dicionário testado no PostgreSQL local | Supavisor real |
| 02 | Jsonb; leitura/gravação local | Supabase real |
| 03 | catálogo, slugs e comparação; comparação simulada | aplicar e validar o SQL no banco de destino |
| 04 | importação idempotente com dados fictícios no banco local; SQL real versionado | executar e validar no banco de destino |
| 05 | gravação transacional, validação e rollback testados localmente | Supabase real |
| 06 | resumo/padrão humano e resumo ausente testados localmente | integração front-end |
| 07 | estados e oito mensagens testados localmente | integração front-end |
| 08 | resposta estruturada, timeout e resposta inválida simulados | Grok e contrato do provedor |
| 09 | reserva, concorrência, idempotência e recuperação testadas localmente | carga e ambiente Vercel/Supavisor |
| 10 | múltiplos slugs ativos e inválidos testados localmente | exercitar com o SQL real no banco de destino |
| 11 | booleano estrito e registro de consentimento testados | aprovação do texto e operação real |
| 12 | idempotência e limitador persistente implementados; idempotência exercitada no fluxo local | abuso distribuído e ambiente real |
| 13 | PATCH e status testados localmente | Supabase e painel reais |
| 14 | normalização e link testados localmente | números reais devem ser confirmados pela equipe |
| 15 | consulta a usuário ativo e rotas eu/me implementadas; autenticação local exercitada | desativação de usuário e painel reais |
| 16 | lista sem telefone/email verificada localmente | painel real |
| 17 | cinco status mantidos e documentados; atualização exercitada | apresentação visual do front-end |
| 18 | GET/POST/PUT/PATCH implementados e perfil simulado | testes completos de gestão no banco e integração real |
| 19 | triagem separada da decisão humana, PATCH testado | revisão operacional |
| 20 | arquivos, docs, testes e exclusões de distribuição; ambiente virtual novo utilizado | execução efetiva Linux; cache da antiga pasta bloqueado pela revisão automática |
| 21 | configuração, RLS e papel restrito testados localmente; busca de padrões de segredos sem achados | auditoria de privacidade, DNS rebinding, cron e infraestrutura reais |

Uma busca por padrões comuns em arquivos de trabalho e blobs textuais do histórico não identificou credenciais; não é uma prova de ausência de segredos. A revisão automática bloqueou a exclusão recursiva do diretório de cache `src/routes/__pycache__`; os módulos antigos `.py` foram removidos, `src/routes.py` é importado e `.vercelignore` exclui caches da distribuição.
