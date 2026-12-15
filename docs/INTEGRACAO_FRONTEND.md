# Integração com o front-end

## Humanize

Com `CHAT_CONTACT_STAGE=before_ai`, o fluxo é **Contato → Conversa → Análise → Enviado**. Crie a sessão com `POST /api/chat/sessoes` e mostre um formulário curto de nome e telefone antes de abrir o chat. Exiba junto aos campos o aviso acordado.

> Usamos apenas nome e telefone, para a equipe responder você. A conversa com a IA não fica guardada, só o resumo.

Envie o formulário a `POST /api/chat/sessoes/{id}/contato` e use `X-Session-Token` nas operações do chat. As mensagens enviadas à IA devem conter a descrição da obra. O servidor filtra padrões pessoais do texto e mantém o contato da sessão fora do contexto da IA.

Use `etapa` e `mensagens_restantes` da resposta para avançar a interface. Gere uma `Idempotency-Key` por mensagem e preserve a mesma chave e o mesmo corpo ao reenviar. A resposta `409 CHAT_OCUPADO` indica processamento em andamento. Renderize a resposta da IA como texto. Se a IA falhar, use `POST /api/chat/sessoes/{id}/encaminhar` e siga para o envio humano com o contato já informado. Para corrigir os dados, use `PUT /api/chat/sessoes/{id}/contato`.

Finalize com `POST /api/solicitacoes`, enviando `sessao_id`, `sessao_token` e uma `Idempotency-Key` própria para o envio. A solicitação só aparece no painel após esse POST. Se o cliente abandonar a sessão, o contato permanece temporário até a limpeza. Trate `422 VALIDACAO_INVALIDA` usando `erro.campos` e exiba uma mensagem própria para `500 ERRO_INTERNO`.

## Catálogo e painel

Consuma `/api/catalogo` nas telas Início, Produtos, Detalhe e Comparar. Resolva os caminhos `assets/img/produtos/...` no front-end e mantenha o selo “Padrão COPASA” das caixas sifonadas na interface. Dimensão e peso são `medida_cm` e `peso_aprox_kg`. A gestão dos produtos usa `/api/admin/produtos`, incluindo a alteração de visibilidade.

Leia `sob_medida` de `GET /api/solicitacoes` para exibir e filtrar a coluna. Use `em_atendimento` para o rótulo “Em atendimento” e para a contagem. O detalhe fornece os dados do cliente em `contato`, a decisão humana em `atendimento`, os produtos e as pendências em `relatorio`. Consulte `CONTRATO_API.md` para os nomes dos campos e as rotas administrativas.
