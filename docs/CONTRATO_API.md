# Contrato da API

A documentação OpenAPI em `/docs` descreve os modelos. Os erros usam `{"erro":{"codigo":"...","mensagem":"..."}}`. Um erro `422 VALIDACAO_INVALIDA` inclui também `campos`, por exemplo `["telefone"]`, apenas com nomes de campos. A lista pode ficar vazia em erros do corpo inteiro. Respostas inesperadas retornam `500 ERRO_INTERNO`.

## Catálogo público

- `GET /api/catalogo/aplicacoes` e `/categorias`: itens ativos; categorias incluem `slug`, `selo`, `ordem`.
- `GET /api/catalogo/produtos?categoria=<slug>&aplicacao=<slug>&busca=<texto>`; também aceita `categoria_id`, `aplicacao_id`. Itens incluem campos do produto, categoria, `categoria_slug` e lista `aplicacoes`.
- `GET /api/catalogo/produtos/{slug}` aceita slug ou ID numérico. Listagem, detalhe e comparação incluem `medida_cm` (texto ou null) e `peso_aprox_kg` (número ou null).
- `GET /api/catalogo/comparar?produtos=slug1,slug2` (ou `ids=1&ids=2`): dois ou três distintos, ativos e da mesma categoria; inexistente 404; seleção inválida 422.

## Acesso interno

`POST /api/auth/login` recebe `email`, `senha` e retorna `access_token` e `token_type`. Use `Authorization: Bearer <token>`. `GET /api/auth/eu` e `/me` retornam id, nome, email e perfil do usuário ativo. Usuários internos autenticados consultam `GET /api/solicitacoes` e `GET /api/solicitacoes/{id}`. A listagem inclui `sob_medida` e omite telefone e e-mail. O detalhe inclui `contato`, `relatorio`, `atendimento` e o `link_whatsapp` legado no topo. `PATCH /api/solicitacoes/{id}` aceita `status`, `sob_medida` e `responsavel_id` (pode ser null). Os status aceitos são `nova`, `em_atendimento`, `concluida` e `cancelada`.

`GET` e `POST /api/admin/produtos`, `PUT` e `PATCH /api/admin/produtos/{id}` exigem perfil admin. PATCH recebe `{"ativo":false}`. O PUT atualiza os campos, adiciona os IDs ativos enviados em `aplicacao_ids` e preserva associacoes nao removidas; para remover vinculos existentes, envie seus IDs em `remover_aplicacao_ids`. A lista administrativa inclui aplicacoes inativas com `ativo:false`; o catalogo publico continua omitindo aplicacoes inativas. `POST /api/admin/categorias` e `POST /api/admin/usuarios` tambem exigem admin.

## Solicitações públicas

`POST /api/solicitacoes` exige `Idempotency-Key` aleatória, única, ASCII, de 16 a 128 caracteres, e `consentimento_dados: true` (booleano estrito). Repita a mesma chave e o mesmo corpo em uma nova tentativa; reutilizar a chave com outros dados retorna 409. Para atendimento direto, envie `nome_cliente` e `telefone`. Para finalizar uma sessão, envie `sessao_id` e `sessao_token` de uma sessão em `analise` ou `contato`. O servidor exige consentimento registrado na sessão, reutiliza o contato e a triagem e grava a data e a versão do aviso aceito. Campos de contato adicionais devem corresponder aos da sessão; use a rota de atualização para corrigi-los. A decisão administrativa `sob_medida` pertence ao painel.

## Chat

1. `POST /api/chat/sessoes` retorna `sessao_id`, `sessao_token`, `etapa=aviso_privacidade` e o texto do aviso. Guarde o token fora da URL e use `X-Session-Token` nas rotas de sessão.
2. Mostre o aviso e envie `POST /api/chat/sessoes/{id}/consentimento` com `{"consentimento":true}`. Se houver recusa (`false`), a sessão é apagada. A API registra data e versão do aviso aceito antes de prosseguir.
3. Com `CHAT_CONTACT_STAGE=before_ai` (padrão), a próxima etapa é `coleta_dados`; `POST /api/chat/sessoes/{id}/contato` recebe nome e telefone e avança para `conversa`. Com `after_ai`, a sessão vai direto para `conversa`; registre o contato após encaminhar para atendimento humano.
4. `POST /api/chat/sessoes/{id}/mensagens` recebe `{"mensagem":"..."}`. Use `Idempotency-Key` de 16 a 128 caracteres ASCII e mantenha chave e corpo nos reenvios. Mensagens aceitas renovam `CHAT_SESSION_TTL_MINUTES` (30 minutos por padrão). Uma sessão processa uma mensagem por vez, com reserva de `CHAT_PROCESSING_LEASE_SECONDS` (90 s por padrão). A resposta inclui `resposta`, `triagem`, `etapa`, `conversa_finalizada` e `mensagens_restantes`. Após o limite de mensagens bem-sucedidas (oito por padrão), a sessão passa a `analise`. Com `CHAT_EARLY_HANDOFF_ENABLED=true`, a análise também pode começar antes quando os critérios do servidor forem atendidos.
5. Use `PUT /api/chat/sessoes/{id}/contato` para corrigir contato fora de um processamento em curso. Use `POST /api/chat/sessoes/{id}/encaminhar` para prosseguir com atendimento humano, inclusive após falha da IA. A solicitação só é criada no POST final, que remove a sessão e o contexto temporário. Sessões abandonadas expiram e são removidas pela limpeza agendada.

A triagem contém resumo, necessidade, aplicação, produtos, medidas, circulação, pendências e sinalização de encaminhamento; o servidor valida produtos e aplicação contra registros ativos. Pedidos explícitos de humano podem avançar sem chamar a IA. A Groq/RAG consulta o catálogo atual e o histórico temporário filtrado a cada mensagem. Respostas da IA e dados técnicos são filtrados e validados antes do uso. `POST /api/chat/mensagens` antigo retorna 410.

Falhas do provedor, JSON inválido ou referência fora do catálogo retornam `503 IA_INDISPONIVEL`; falhas transitórias do PostgreSQL retornam `503 BANCO_INDISPONIVEL`. A mensagem com falha não consome o contador e pode ser reenviada após recuperação. Consulte `INTELIGENCIA_ARTIFICIAL.md` para detalhes.

## Painel de atendimento

`GET /api/solicitacoes/contagem` requer Bearer de funcionário ou administrador ativo e retorna `total`, `novas`, `em_atendimento`, `concluidas` e `canceladas`. A migração incorpora os registros com o status antigo `aguardando_cliente` à contagem de `em_atendimento`.

`GET /api/solicitacoes/{id}` também requer Bearer e preserva as propriedades anteriores da solicitação no topo. Acrescenta:

- `contato` inclui `nome`, `telefone`, `email` opcional e `link_whatsapp`. Os campos `consentimento_dados`, `consentimento_em` e `versao_aviso_privacidade` indicam o aceite registrado na solicitação. O link abre o WhatsApp para um número brasileiro válido e pode ser `null` para dados legados inválidos.
- `relatorio`: `null` quando não houve triagem por IA; caso exista, tem `gerado_por_ia`, `requer_validacao_humana`, `resumo`, `necessidade`, `aplicacao` como `{slug,nome}` ou `null`, `aplicacao_slug`, `medidas_informadas`, `local`, `circulacao`, `informacoes_pendentes` e `produtos_interesse`. `gerado_por_ia` pode ser `null` para relatório legado cuja origem não foi registrada. Valores de circulação são os códigos `pedestres`, `veiculos`, `outras`, `desconhecida` ou null; o front-end pode apresentá-los com rótulos localizados.
- Cada `produtos_interesse` contém `id`, `slug`, `nome`, `imagem_url` e `categoria` (`{id,slug,nome}` ou null), obtidos do PostgreSQL. A lista pode estar vazia. A consulta preserva produtos que foram ocultados após o registro; novas sugestões são validadas contra produtos ativos.
- `atendimento`: `sob_medida` (`true`, `false` ou `null`), `responsavel_id` e `responsavel_nome`; nome e ID ficam null se nao houver responsavel. `PATCH /api/solicitacoes/{id}` distingue campo omitido de `sob_medida: null`. Somente admin pode enviar `responsavel_id`; o destino deve ser funcionario ativo.

A forma de `relatorio.aplicacao` mudou de slug em texto para objeto; o slug anterior é fornecido em `relatorio.aplicacao_slug`. `produto_slug` e `produto_interesse` permanecem como aliases do primeiro produto, e `produto_slugs` contém os slugs validados. Para registros anteriores à associação relacional, a migração tenta associar o `produto_slug` existente sem inventar dados. Nenhum ID ou URL retornado vem da IA.

Campos técnicos são filtrados e validados novamente antes da gravação, mas o filtro é heurístico e não assegura a remoção de todos os dados pessoais. Não habilite o provedor sem revisar o risco, seus termos de retenção e o fluxo completo.


## Tabela única de rotas

As respostas abaixo descrevem o sucesso. Erros comuns: 422 validação, 401 autenticação/sessão inválida, 403 perfil, 404 não encontrado, 409 estado/conflito/idempotência, 413 tamanho, 429 limite, 503 IA. Erros usam o objeto `erro` descrito acima; falhas inesperadas retornam 500 genérico. `Bearer` significa JWT de funcionário/admin ativo; `admin` significa JWT de administrador ativo; `sessão` significa `X-Session-Token` válido.

| Método | Endpoint | Autenticação | Parâmetros / payload | Resposta e erros relevantes |
|---|---|---|---|---|
| GET | `/health` | pública | — | status |
| GET | `/api/health` | pública | — | status |
| GET | `/api/health/ready` | Bearer | — | status do banco; 401/500 |
| GET | `/api/internal/limpar-sessoes` | CRON_SECRET Bearer | — | status; 404 se segredo incorreto |
| POST | `/api/auth/login` | pública | email, senha | JWT; 401/422/429 |
| GET | `/api/auth/eu` | Bearer | — | id, nome, email, perfil; 401 |
| GET | `/api/auth/me` | Bearer | — | mesmo retorno de `/eu` |
| GET | `/api/catalogo/aplicacoes` | pública | — | aplicações ativas |
| GET | `/api/catalogo/categorias` | pública | — | categorias ativas |
| GET | `/api/catalogo/produtos` | pública | query categoria, aplicacao, IDs e busca opcionais | produtos ativos |
| GET | `/api/catalogo/produtos/{slug}` | pública | slug ou ID | produto; 404 |
| GET | `/api/catalogo/comparar` | pública | query produtos ou IDs, 2–3 distintos | lista; 404/422 |
| POST | `/api/chat/sessoes` | pública | — | UUID, token, etapa; 429 |
| POST | `/api/chat/sessoes/{sid}/consentimento` | sessão | consentimento booleano estrito | etapa; 401/409/422 |
| POST | `/api/chat/sessoes/{sid}/contato` | sessão | nome_cliente, telefone, email opcional | etapa; 401/409/422 |
| PUT | `/api/chat/sessoes/{sid}/contato` | sessão | contato corrigido completo | etapa; 401/409/422 |
| POST | `/api/chat/sessoes/{sid}/mensagens` | sessão | mensagem; Idempotency-Key opcional | resposta, triagem, etapa; 401/409/422/429/503 |
| POST | `/api/chat/sessoes/{sid}/encaminhar` | sessão | — | etapa contato; 401/409 |
| POST | `/api/chat/mensagens` | pública | legado | 410, sessão obrigatória |
| POST | `/api/solicitacoes` | pública | contato ou credenciais de sessão; Idempotency-Key obrigatória | solicitação; 401/409/422/429 |
| GET | `/api/solicitacoes` | Bearer | — | lista incluindo sob_medida; 401 |
| GET | `/api/solicitacoes/contagem` | Bearer | — | contagens por status; 401 |
| GET | `/api/solicitacoes/{solicitacao_id}` | Bearer | ID | detalhe, relatório e WhatsApp; 401/404 |
| PATCH | `/api/solicitacoes/{solicitacao_id}` | Bearer | status, sob_medida, responsavel_id opcionais | detalhe atualizado; 401/404/422 |
| GET | `/api/admin/produtos` | admin | — | lista incluindo ocultos; 401/403 |
| POST | `/api/admin/produtos` | admin | ProdutoInput no OpenAPI | produto; 401/403/409/422 |
| PUT | `/api/admin/produtos/{produto_id}` | admin | ProdutoInput completo | produto; 401/403/404/409/422 |
| PATCH | `/api/admin/produtos/{produto_id}` | admin | ativo booleano | produto; 401/403/404/422 |
| POST | `/api/admin/categorias` | admin | nome, slug, descricao opcional | categoria; 401/403/409/422 |
| POST | `/api/admin/usuarios` | admin | nome, email, senha, perfil | usuário sem hash; 401/403/409/422 |

## Equipe e atribuicao

`GET /api/admin/equipe` exige Bearer de administrador ativo e retorna somente funcionarios ativos no formato `{id,nome}`. O PATCH de solicitacao aceita `responsavel_id` apenas para admin; o destino precisa ser funcionario ativo. Funcionarios podem atualizar status e `sob_medida`, mas nao atribuir solicitacoes.

No `PATCH /api/solicitacoes/{id}`, campo omitido preserva o valor atual. `sob_medida: true` indica sob medida, `false` indica nao personalizado e `null` indica ainda nao avaliado. A coluna e nullable desde `001_upgrade.sql`.

No PUT administrativo de produto, associacoes de aplicacao existentes permanecem por padrao. Envie IDs ativos a `aplicacao_ids` para adicionar; envie IDs atualmente vinculados a `remover_aplicacao_ids` para remover. A API publica continua retornando somente aplicacoes ativas.
