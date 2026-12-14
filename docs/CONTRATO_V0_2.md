# Contrato de integração v0.2

Prefixo `/api`; JSON UTF-8. Os códigos de erro usam `{ "erro": { "codigo": "...", "mensagem": "..." } }`. `ESTADO_INVALIDO` usa HTTP 409 e `SESSAO_EXPIRADA` usa HTTP 410. Para ID ou token incorreto, a sessão retorna 404 sem diferenciar o motivo.

O chat encaminha ao atendimento humano sem chamar IA externa. A finalidade pode ser estimada localmente por palavras fixas e precisa ser confirmada; o relatório não copia o histórico, que é temporário e apagado ao finalizar, descartar ou expirar.

## Sessões

1. `POST /chat/sessoes` retorna HTTP 201 com `sessao_id`, `token`, `estado`, `mensagem`, `origem`, `mensagens_restantes` e `expira_em`. Guarde o token de forma segura.
2. Nas demais chamadas use `X-Sessao-Token: <token>`.
3. `POST /chat/sessoes/{id}/mensagens` recebe `{"conteudo":"Preciso de drenagem"}` e retorna `estado`, `mensagem`, `origem` (`ia` ou `sistema`), `acao` (`continuar` ou `solicitar_contato`), `mensagens_restantes` e `expira_em`.
4. `GET /chat/sessoes/{id}/status` retorna estado, ação, mensagens restantes, expiração e `informacoes_coletadas`, sem o histórico.
5. `POST /chat/sessoes/{id}/finalizar` recebe `{"nome_cliente":"Cliente Demo","telefone":"31900000000","aceite_lgpd":true}` e devolve 201 com ID e status, sem contato. Para descartar, envie `{"descartar":true}` e receba 200 com estado `finalizada`.

Exemplo do rascunho: `{"finalidade":"drenagem","medidas_informadas":{"largura_cm":40,"comprimento_cm":null,"altura_cm":null}}`. Campos ausentes de informações coletadas não devem ser interpretados como valores conhecidos. Há até oito mensagens do cliente por sessão; limite excedido retorna 429.

## Solicitações

O detalhe e `/relatorio` retornam o relatório v2: `resumo`, `finalidade`, `medidas_informadas` com `largura_cm`, `comprimento_cm` e `altura_cm`, `local_instalacao`, `produtos_relacionados` como lista de `{id,nome}`, `sob_medida`, `informacoes_pendentes`, `validacao_tecnica_necessaria` e `encaminhar_atendente`. Campos desconhecidos podem ser `null`. `PATCH /solicitacoes/{id}` aceita `status` e/ou `sob_medida`; `PATCH /solicitacoes/{id}/status` aceita só `status`.

As mudanças em relação à v0.1 exigem adaptação para o formato de relatório, uso do token e das rotas de sessão, `aguardando_cliente` e mínimo de 12 caracteres ao criar senha. `POST /chat` permanece disponível com histórico stateless e saída v0.1; o fluxo preferencial é o de sessão.
