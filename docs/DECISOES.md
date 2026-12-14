# Decisões do backend

| Decisão | Implementação e situação |
|---|---|
| D1 | Rotas canônicas no prefixo `/api`; aliases `/api/catalogo/*`, `/api/admin/*` e `/api/chat/mensagens` mantidos fora do Swagger. O corpo antigo do chat não é compatível com o contrato novo. Validar com o front. |
| D2 | Conversas não são persistidas; a migração remove `mensagens`. Confirmar a mudança com a equipe. |
| D3 | Coleta no formulário: nome, telefone e aceite; relatório guarda o resumo. Confirmar. |
| D4 | Saídas da IA: `pergunta`, `relatorio`, `encaminhar`. |
| D5 | Status inclui `aguardando_cliente` além dos quatro valores anteriores. Avisar o front. |
| D6 | JWT Bearer, `/me` e logout sem estado. Logout não revoga o token; cookie e revogação continuam pendentes. |
| D7 | WhatsApp para o telefone do cliente, com prefixo do país; usa somente o primeiro nome. |
| D8 | Produto com `medidas`, `imagem`, `caracteristicas` em array JSONB e categoria obrigatória. |
| D9 | Funcionários leem todas as solicitações, mas só alteram as não atribuídas ou atribuídas a si; admins podem alterar todas. Validar com a empresa. |
| D10 | Senha de usuário com mínimo de 12 caracteres. Avisar o front. |
| D11 | Duas tentativas de IA e, em falha, resposta 200 `encaminhar`. Confirmar com o front. |
| D12 | Limites distintos de conversa e por IP. O histórico é controlado pelo cliente, portanto o limite por IP é a principal barreira contra falsificação. |

O contrato resumido tem precedência sobre o formato antigo de chat e o schema antigo. A migração fornecida é destrutiva e exclusiva de desenvolvimento: descarta solicitações, relatórios e mensagens legados, pois não há aceite temporal comprovável e os dados antigos podem conter informações excedentes. A migração não é plano seguro para dados reais.

Pendências: dados reais de produtos, critérios de sob medida, perguntas guiadas (P4), permissões (D9), provedor/modelo/chave, número de WhatsApp, domínios CORS, privacidade e retenção, avaliação dos dados enviados à IA (P7), e confirmação das decisões sinalizadas. A exclusão LGPD por API não foi implementada.
