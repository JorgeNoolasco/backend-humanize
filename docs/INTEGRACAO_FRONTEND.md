# Integração com o front-end

O repositório contém o backend; o front-end deve acompanhar os estados retornados pela API. Consulte `CONTRATO_API.md` e o OpenAPI em `/docs` para os modelos completos.

## Fluxo do cliente

1. Crie uma sessão com `POST /api/chat/sessoes`. Guarde `sessao_token` em armazenamento protegido e envie `X-Session-Token` nas operações da sessão; nunca coloque o token na URL.
2. A primeira etapa é `aviso_privacidade`. **Antes de enviar nome e telefone**, mostre o aviso e faça a chamada obrigatória abaixo. Enviar contato diretamente nessa etapa retorna `409 ETAPA_INVALIDA`.

   ```http
   POST /api/chat/sessoes/{sessao_id}/consentimento
   X-Session-Token: {sessao_token}
   Content-Type: application/json

   {"consentimento": true}
   ```

   A resposta informa a próxima etapa. Se a pessoa recusar, envie `{"consentimento": false}`; a sessão será encerrada e removida.
3. Com `CHAT_CONTACT_STAGE=before_ai`, a etapa seguinte é `coleta_dados`: envie nome e telefone para `POST /api/chat/sessoes/{id}/contato` antes de abrir a conversa. Com `after_ai`, a conversa começa após o consentimento e o contato pode ser registrado depois do encaminhamento humano.
4. Em `conversa`, envie a descrição da obra a `POST /api/chat/sessoes/{id}/mensagens`. Use `etapa`, `conversa_finalizada` e `mensagens_restantes` recebidos do servidor para atualizar a interface. Não presuma que a conversa sempre termina na oitava mensagem.
5. Gere uma `Idempotency-Key` ASCII de 16 a 128 caracteres por mensagem e preserve a mesma chave e o mesmo corpo ao reenviar. `409 CHAT_OCUPADO` indica processamento em andamento. Uma resposta tardia não deve substituir um encaminhamento já concluído.
6. Se a pessoa pedir atendimento humano ou a IA ficar indisponível, use `POST /api/chat/sessoes/{id}/encaminhar`. Para corrigir contato já informado, use `PUT /api/chat/sessoes/{id}/contato`.
7. Finalize somente após a confirmação do cliente com `POST /api/solicitacoes`, enviando `sessao_id`, `sessao_token`, `consentimento_dados: true` e uma `Idempotency-Key` própria do envio. O backend reutiliza o contato da sessão e remove a sessão após a gravação. Para um pedido direto sem sessão, envie nome, telefone e consentimento verdadeiro.

Mostre erros `422 VALIDACAO_INVALIDA` usando `erro.campos`; ofereça uma mensagem adequada para `500 ERRO_INTERNO`. Falhas da IA (`503 IA_INDISPONIVEL`) e falhas transitórias do PostgreSQL (`503 BANCO_INDISPONIVEL`) mantêm o contato disponível para encaminhamento. A solicitação só aparece no painel depois do POST final. Sessões abandonadas expiram e são removidas pela limpeza agendada.

## Groq e recuperação contextual

A integração Groq/RAG preserva as rotas e campos públicos. A resposta pode avançar para `analise` antes do limite quando o encaminhamento, o resumo e a necessidade atendem aos critérios do servidor. Um pedido explícito de humano pode ir para `contato` sem chamada à IA. O front-end deve continuar exigindo a confirmação do cliente antes do POST de solicitação.

Renderize respostas da IA como texto, nunca como HTML. O servidor filtra dados pessoais conhecidos e consulta o catálogo atual a cada mensagem; não envie contato ao provedor. O filtro é heurístico e não garante identificar toda informação pessoal.

## Catálogo e painel

Consuma `/api/catalogo` nas telas Início, Produtos, Detalhe e Comparar. Resolva os caminhos `assets/img/produtos/...` no front-end e mantenha o selo “Padrão COPASA” das caixas sifonadas. Dimensão e peso são `medida_cm` e `peso_aprox_kg`; a gestão usa `/api/admin/produtos`, incluindo alteração de visibilidade.

Consulte `GET /api/solicitacoes/contagem` e `GET /api/solicitacoes/{id}` com Bearer de funcionário. Use `em_atendimento` para o rótulo “Em atendimento” e para a contagem. O detalhe fornece dados em `contato`, decisão humana em `atendimento` e produtos e pendências em `relatorio`. Verifique `relatorio=null`, aplicação ou contato legado sem valor e telefone inválido antes de exibir ações. Para compatibilidade, os campos antigos continuam no topo; `relatorio.aplicacao` é um objeto e leitores do slug devem usar `relatorio.aplicacao_slug`. Apresente circulação com rótulo amigável e use os identificadores reais dos produtos retornados pelo backend. Leia `sob_medida` para exibir e filtrar a coluna.
