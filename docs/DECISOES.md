# Decisões e pendências

| Decisão | Escolha e validação pendente |
|---|---|
| D1 | Rotas canônicas e aliases de catálogo/admin; confirmar compatibilidade com o front. |
| D2 | Histórico temporário em `chat_sessoes`; contexto zerado nos estados terminais e vencimento. Confirmar retenção com a equipe. |
| D3 | Formulário final coleta nome, telefone e aceite datado. Confirmar com a equipe. |
| D4 | Relatório persistido v2 usa medidas estruturadas e nulos; avisar o front. |
| D5 | Cinco estados de solicitação, incluindo `aguardando_cliente`; avisar o front. |
| D6 | JWT Bearer; logout sem revogação do token. |
| D7 | WhatsApp aponta para o telefone do cliente com código de país e primeiro nome. |
| D8 | Produto com categoria obrigatória, medidas em texto, imagem e características JSONB. |
| D9 | Funcionário lê todas as solicitações e altera apenas as não atribuídas ou atribuídas a ele; validar com a empresa. |
| D10 | Senha mínima de 12 caracteres na criação de usuário; avisar o front. |
| D11 | Após duas falhas da IA, sessão aguarda dados com aviso do sistema; finalizar não depende da IA. |
| D12 | O banco conta as mensagens da sessão; limites por IP adicionais ficam em memória. |
| D13 | UUID + token secreto na sessão; banco guarda SHA-256 do token e HMAC do IP. |
| D14 | Backend seleciona produtos e fornece dados ao modelo; o modelo não executa consultas. |
| D15 | Saudação configurável é mensagem do sistema sem chamada de IA; confirmar com o front. |
| D16 | Sessões e relatório passam ao contrato v0.2; `/api/chat` continua como adaptador v0.1. Avisar o front. |

O caminho v0.1 recebe relatório não confiável; medidas em texto não são convertidas automaticamente para eixos, pois isso poderia inventar uma dimensão. Na falha total da IA, usa-se um trecho limitado das mensagens do cliente para evitar que o atendente perca a necessidade; essa informação passa a integrar o relatório persistente e deve constar da avaliação LGPD.

Dados reais dos produtos, critérios de sob medida, objetivos P4, permissões D9, provedor/modelo/chave P7, número WhatsApp, domínios CORS, texto de privacidade, retenção e tratamento de dados enviados à IA dependem da empresa/equipe. O filtro de identificação de dados pessoais em texto livre não é completo. A migração de desenvolvimento é destrutiva.
