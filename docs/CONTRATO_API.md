# Contrato da API

A documentação OpenAPI em `/docs` descreve os modelos. Os erros usam `{"erro":{"codigo":"...","mensagem":"..."}}`. Um erro `422 VALIDACAO_INVALIDA` inclui também `campos`, por exemplo `["telefone"]`, apenas com nomes de campos. A lista pode ficar vazia em erros do corpo inteiro. Respostas inesperadas retornam `500 ERRO_INTERNO`.

## Catálogo público

- `GET /api/catalogo/aplicacoes` e `/categorias`: itens ativos; categorias incluem `slug`, `selo`, `ordem`.
- `GET /api/catalogo/produtos?categoria=<slug>&aplicacao=<slug>&busca=<texto>`; também aceita `categoria_id`, `aplicacao_id`. Itens incluem campos do produto, categoria, `categoria_slug` e lista `aplicacoes`.
- `GET /api/catalogo/produtos/{slug}` aceita slug ou ID numérico. Listagem, detalhe e comparação incluem `medida_cm` (texto ou null) e `peso_aprox_kg` (número ou null).
- `GET /api/catalogo/comparar?produtos=slug1,slug2` (ou `ids=1&ids=2`): dois ou três distintos, ativos e da mesma categoria; inexistente 404; seleção inválida 422.

## Acesso interno

`POST /api/auth/login` recebe `email`, `senha` e retorna `access_token` e `token_type`. Use `Authorization: Bearer <token>`. `GET /api/auth/eu` e `/me` retornam id, nome, email e perfil do usuário ativo. Usuários internos autenticados consultam `GET /api/solicitacoes` e `GET /api/solicitacoes/{id}`. A listagem inclui `sob_medida` e omite telefone e e-mail. O detalhe inclui `contato`, `relatorio`, `atendimento` e o `link_whatsapp` legado no topo. `PATCH /api/solicitacoes/{id}` aceita `status`, `sob_medida` e `responsavel_id` (pode ser null). Os status aceitos são `nova`, `em_atendimento`, `concluida` e `cancelada`.

`GET` e `POST /api/admin/produtos`, `PUT` e `PATCH /api/admin/produtos/{id}` exigem admin. PATCH recebe `{"ativo":false}`. PUT substitui os campos do modelo e as aplicações de `aplicacao_ids`. O cadastro e a edição aceitam `medida_cm` e `peso_aprox_kg`. `POST /api/admin/categorias` e `POST /api/admin/usuarios` também exigem admin. Slug repetido, nome de categoria repetido e e-mail repetido retornam 409 com `SLUG_REPETIDO`, `NOME_REPETIDO` ou `EMAIL_REPETIDO`. Categoria de produto inexistente retorna `422 CATEGORIA_INVALIDA`.

## Solicitações públicas

`POST /api/solicitacoes` exige `Idempotency-Key` aleatória, única, ASCII, de 16 a 128 caracteres. Repita a mesma chave e corpo em nova tentativa. Uma chave reutilizada com outros dados gera 409. Para atendimento direto, envie `nome_cliente` e `telefone`. Clientes legados podem enviar `email`, `mensagem_inicial` e o campo `consentimento_dados`, cujo valor é ignorado. Para finalizar o chat, envie `sessao_id` e `sessao_token` de uma sessão na etapa `analise` ou `contato`. O servidor reutiliza o contato e a triagem da sessão. Campos de contato adicionais devem corresponder aos da sessão, sob pena de 409. A decisão administrativa `sob_medida` pertence ao painel.

## Chat

1. `POST /api/chat/sessoes` retorna `sessao_id`, `sessao_token`, `etapa` e `mensagem`. A configuração padrão `CHAT_CONTACT_STAGE=before_ai` começa em `coleta_dados`. Com `after_ai`, começa em `conversa`. Use `X-Session-Token` nas rotas de sessão e guarde a credencial fora da URL.
2. Em `coleta_dados`, `POST /api/chat/sessoes/{id}/contato` recebe `nome_cliente` e `telefone` e avança para `conversa`. A API ainda aceita e-mail opcional para clientes legados. O formulário apresenta o aviso de privacidade junto aos campos.
3. `POST /api/chat/sessoes/{id}/mensagens` recebe `{"mensagem":"..."}`. Use `Idempotency-Key` de 16 a 128 caracteres ASCII e mantenha a chave e o corpo nos reenvios. Uma chave reutilizada com outra mensagem retorna 409. Mensagens aceitas renovam `CHAT_SESSION_TTL_MINUTES` (30 minutos por padrão). Uma sessão processa uma mensagem por vez, com reserva de `CHAT_PROCESSING_LEASE_SECONDS` (90 s por padrão). A resposta inclui `resposta`, `triagem`, `etapa`, `conversa_finalizada` e `mensagens_restantes`. Após o limite de mensagens bem-sucedidas (oito por padrão), a sessão passa a `analise`. Com `CHAT_EARLY_HANDOFF_ENABLED=true`, a análise também pode começar quando a IA recomenda o encaminhamento e a triagem atende aos critérios do servidor.
4. Use `PUT /api/chat/sessoes/{id}/contato` para corrigir o contato fora de um processamento em curso. Use `POST /api/chat/sessoes/{id}/encaminhar` para avançar a `contato` e prosseguir com atendimento humano, inclusive após falha da IA. Com `after_ai`, registre o contato nessa etapa. A solicitação só é criada no POST final, que elimina a sessão e o contexto temporário. Sessões abandonadas vencem e são removidas pela limpeza agendada.

A triagem pode conter resumo, necessidade, aplicacao, produto_interesse, produto_slug, produto_slugs (lista), medidas_informadas, local, circulacao, sob_medida, informacoes_pendentes e encaminhar_funcionario. O produto e aplicação são validados contra registros ativos. O filtro de privacidade não garante detectar todos os dados pessoais; não habilite IA sem revisão e validação. A IA pode estar desabilitada ou retornar erro 503; ofereça encaminhamento humano. `POST /api/chat/mensagens` antigo retorna 410, pois aceitava histórico sem proteção de sessão.


## Painel de atendimento

`GET /api/solicitacoes/contagem` requer Bearer de funcionário ou administrador ativo e retorna `total`, `novas`, `em_atendimento`, `concluidas` e `canceladas`. A migração incorpora os registros com o status antigo `aguardando_cliente` à contagem de `em_atendimento`.

`GET /api/solicitacoes/{id}` também requer Bearer e preserva as propriedades anteriores da solicitação no topo. Acrescenta:

- `contato` inclui `nome`, `telefone`, `email` opcional e `link_whatsapp`. Os campos históricos `consentimento_dados`, `consentimento_em` e `versao_aviso_privacidade` retornam `false`, `null` e `null` para novas solicitações. O link abre o WhatsApp para um número brasileiro válido e pode ser `null` para dados legados inválidos.
- `relatorio`: `null` quando não houve triagem por IA; caso exista, tem `gerado_por_ia`, `requer_validacao_humana`, `resumo`, `necessidade`, `aplicacao` como `{slug,nome}` ou `null`, `aplicacao_slug`, `medidas_informadas`, `local`, `circulacao`, `informacoes_pendentes` e `produtos_interesse`. `gerado_por_ia` pode ser `null` para relatório legado cuja origem não foi registrada. Valores de circulação são os códigos `pedestres`, `veiculos`, `outras`, `desconhecida` ou null; o front-end pode apresentá-los com rótulos localizados.
- Cada `produtos_interesse` contém `id`, `slug`, `nome`, `imagem_url` e `categoria` (`{id,slug,nome}` ou null), obtidos do PostgreSQL. A lista pode estar vazia. A consulta preserva produtos que foram ocultados após o registro; novas sugestões são validadas contra produtos ativos.
- `atendimento`: `sob_medida` e `responsavel_id`; valores podem ser null quando ainda não decididos. `PATCH /api/solicitacoes/{id}` aceita os mesmos campos administrativos de antes e retorna o detalhe atualizado.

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
| POST | `/api/chat/sessoes/{sid}/consentimento` | sessão | legado, somente na antiga etapa de aviso | etapa; 401/409/422 |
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
