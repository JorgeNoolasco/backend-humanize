# Contrato da API

A documentação OpenAPI em `/docs` descreve modelos e campos; este documento registra comportamento adicional. Erros esperados, inclusive validação 422, usam `{"erro":{"codigo":"...","mensagem":"..."}}`. Não se devolvem payloads inválidos. Respostas inesperadas podem ser 500; ausência de IA, 503; limitação, 429; sessão inválida, 401; transição inválida, 409.

## Catálogo público

- `GET /api/catalogo/aplicacoes` e `/categorias`: itens ativos; categorias incluem `slug`, `selo`, `ordem`.
- `GET /api/catalogo/produtos?categoria=<slug>&aplicacao=<slug>&busca=<texto>`; também aceita `categoria_id`, `aplicacao_id`. Itens incluem campos do produto, categoria, `categoria_slug` e lista `aplicacoes`.
- `GET /api/catalogo/produtos/{slug}` aceita slug ou ID numérico.
- `GET /api/catalogo/comparar?produtos=slug1,slug2` (ou `ids=1&ids=2`): dois ou três distintos, ativos e da mesma categoria; inexistente 404; seleção inválida 422.

## Acesso interno

`POST /api/auth/login` recebe `email`, `senha` e retorna `access_token` e `token_type`. Use `Authorization: Bearer <token>`. `GET /api/auth/eu` e `/me` retornam id, nome, email e perfil do usuário ativo. Usuários internos autenticados consultam `GET /api/solicitacoes` e `GET /api/solicitacoes/{id}`; a listagem não inclui telefone ou e-mail. O detalhe inclui `contato`, `relatorio`, `atendimento` e o `link_whatsapp` legado no topo. `PATCH /api/solicitacoes/{id}` aceita `status`, `sob_medida` e `responsavel_id` (pode ser null); perfis internos podem atualizar. Valores de status: `nova`, `em_atendimento`, `aguardando_cliente`, `concluida`, `cancelada`.

Somente admin: `GET` e `POST /api/admin/produtos`, `PUT` e `PATCH /api/admin/produtos/{id}`; PATCH recebe `{"ativo":false}`. PUT substitui os campos do modelo e aplicações; use `aplicacao_ids`. `POST /api/admin/categorias` e `POST /api/admin/usuarios` também exigem admin. O Swagger informa os campos de entrada; especificações e campos estruturados são JSON.

## Solicitações públicas

`POST /api/solicitacoes` requer cabeçalho `Idempotency-Key` aleatório, único, ASCII, de 16 a 128 caracteres. Repita a mesma chave e corpo em nova tentativa. Uma chave reutilizada com outro corpo gera 409. Sem sessão, envie `nome_cliente`, `telefone`, `consentimento_dados: true` e, opcionalmente, `email` e `mensagem_inicial`. Com sessão, envie `consentimento_dados: true`, `sessao_id` e `sessao_token`; os dados de contato previamente validados na sessão são a fonte de verdade. Os campos de contato antigos podem acompanhar o pedido apenas se forem iguais aos da sessão; divergências geram 409. Consentimento false, ausente, null ou string gera 422. Sem sessão, registra pedido humano; com sessão, somente aceita sessão autenticada na etapa de análise ou contato, recupera a triagem do servidor e a grava na mesma transação. O corpo enviado não define `sob_medida` administrativo.

## Chat

1. `POST /api/chat/sessoes` retorna `sessao_id`, `sessao_token`, `etapa` e mensagem de privacidade. Guarde o token em memória protegida e use `X-Session-Token` nas rotas de sessão.
2. `POST /api/chat/sessoes/{id}/consentimento` com `{"consentimento":true}`; false encerra sem criar solicitação. Com `CHAT_CONTACT_STAGE=before_ai`, etapa `coleta_dados`; caso contrário, `conversa`.
3. Em `coleta_dados`, `POST /api/chat/sessoes/{id}/contato` com `nome_cliente`, `telefone`, `email` opcional; vai para `conversa`.
4. `POST /api/chat/sessoes/{id}/mensagens` com `{"mensagem":"..."}` e `Idempotency-Key` de 16 a 128 caracteres ASCII. Repita a mesma chave e corpo em novas tentativas: retorna o resultado anterior; outra mensagem com a mesma chave retorna 409. Sem a chave, a chamada continua compatível, mas não é possível deduplicar reenvios. Uma sessão aceita uma mensagem em processamento por vez; chamadas concorrentes recebem 409 e a reserva expira após `CHAT_PROCESSING_LEASE_SECONDS` (90 s por padrão). A resposta inclui `resposta`, `triagem`, `etapa`, `conversa_finalizada` e `mensagens_restantes`. O servidor conta as mensagens bem-sucedidas, no máximo oito por padrão, e passa para `analise`. Com `CHAT_EARLY_HANDOFF_ENABLED=true`, também pode finalizar quando a IA recomenda e os campos mínimos e pendências são verificados.
5. Para corrigir explicitamente o contato, use `PUT /api/chat/sessoes/{id}/contato` com nome, telefone e e-mail opcional; não é permitido durante uma mensagem em processamento. Com `CHAT_CONTACT_STAGE=after_ai`, após encaminhamento use `POST /api/chat/sessoes/{id}/contato` para preencher o contato. `POST /api/chat/sessoes/{id}/encaminhar` passa para `contato` para atendimento humano, mesmo se a IA estiver indisponível. Finalize pelo POST de solicitação incluindo credencial da sessão. A sessão e contexto são apagados após registro; sessões vencidas são rejeitadas e precisam de limpeza agendada.

A triagem pode conter resumo, necessidade, aplicacao, produto_interesse, produto_slug, produto_slugs (lista), medidas_informadas, local, circulacao, sob_medida, informacoes_pendentes e encaminhar_funcionario. O produto e aplicação são validados contra registros ativos. O filtro de privacidade não garante detectar todos os dados pessoais; não habilite IA sem revisão e validação. A IA pode estar desabilitada ou retornar erro 503; ofereça encaminhamento humano. `POST /api/chat/mensagens` antigo retorna 410, pois aceitava histórico sem proteção de sessão.


## Painel de atendimento

`GET /api/solicitacoes/contagem` requer Bearer de funcionário ou administrador ativo e retorna `total`, `novas`, `em_atendimento`, `aguardando_cliente`, `concluidas` e `canceladas`, calculados no banco. É definido antes da rota dinâmica. A lista continua sem e-mail e telefone.

`GET /api/solicitacoes/{id}` também requer Bearer e preserva as propriedades anteriores da solicitação no topo. Acrescenta:

- `contato`: `nome`, `telefone`, `email` opcional, `consentimento_dados`, `consentimento_em`, `versao_aviso_privacidade`, `link_whatsapp`. O link usa número brasileiro estruturalmente válido; pode ser `null` para dados legados inválidos. Ele apenas abre o WhatsApp; nada é enviado automaticamente. A data e a versão no fluxo com sessão são as registradas no momento do consentimento.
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
| POST | `/api/chat/sessoes/{sid}/consentimento` | sessão | consentimento booleano | etapa; 401/409/422 |
| POST | `/api/chat/sessoes/{sid}/contato` | sessão | nome_cliente, telefone, email opcional | etapa; 401/409/422 |
| PUT | `/api/chat/sessoes/{sid}/contato` | sessão | contato corrigido completo | etapa; 401/409/422 |
| POST | `/api/chat/sessoes/{sid}/mensagens` | sessão | mensagem; Idempotency-Key opcional | resposta, triagem, etapa; 401/409/422/429/503 |
| POST | `/api/chat/sessoes/{sid}/encaminhar` | sessão | — | etapa contato; 401/409 |
| POST | `/api/chat/mensagens` | pública | legado | 410, sessão obrigatória |
| POST | `/api/solicitacoes` | pública | consentimento, contato ou credenciais de sessão; Idempotency-Key obrigatória | solicitação; 401/409/422/429 |
| GET | `/api/solicitacoes` | Bearer | — | lista sem telefone/email; 401 |
| GET | `/api/solicitacoes/contagem` | Bearer | — | contagens por status; 401 |
| GET | `/api/solicitacoes/{solicitacao_id}` | Bearer | ID | detalhe, relatório e WhatsApp; 401/404 |
| PATCH | `/api/solicitacoes/{solicitacao_id}` | Bearer | status, sob_medida, responsavel_id opcionais | detalhe atualizado; 401/404/422 |
| GET | `/api/admin/produtos` | admin | — | lista incluindo ocultos; 401/403 |
| POST | `/api/admin/produtos` | admin | ProdutoInput no OpenAPI | produto; 401/403/422 |
| PUT | `/api/admin/produtos/{produto_id}` | admin | ProdutoInput completo | produto; 401/403/404/422 |
| PATCH | `/api/admin/produtos/{produto_id}` | admin | ativo booleano | produto; 401/403/404/422 |
| POST | `/api/admin/categorias` | admin | nome, slug, descricao opcional | categoria; 401/403/422 |
| POST | `/api/admin/usuarios` | admin | nome, email, senha, perfil | usuário sem hash; 401/403/422 |
