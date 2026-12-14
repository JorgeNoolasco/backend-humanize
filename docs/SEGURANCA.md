# Segurança e riscos

| Ativo | Ameaça | Impacto / probabilidade | Controle e evidência | Risco residual |
|---|---|---|---|
| Painel e solicitações | acesso indevido | alto / média | JWT, perfil consultado no banco em `middlewares/autenticar.py`; testes de login e desativação | vazamento de token até expirar; logout não revoga |
| Banco | SQL injection | alto / média | parâmetros em repositories; teste de busca com sintaxe SQL | manter revisão em novas consultas |
| Interface | XSS | alto / média | JSON, nosniff, validação de URL de imagem; `tests/test_catalogo.py` | front deve usar `textContent` |
| Conta | força bruta | alto / média | Argon2 e limite por IP e e-mail; `tests/test_auth.py` | limite em memória não é distribuído e pode ser contornado por múltiplas origens |
| Custo de IA | abuso | médio / alta | limite por IP e oito mensagens; `middlewares/limite_chat.py` e `tests/test_chat.py` | reinício ou múltiplos processos zeram/dividem contadores |
| Triagem | prompt injection | alto / média | instruções separadas do texto, validação de resposta e IDs; `services/prompt_service.py`, `controllers/chat_controller.py` | filtros não garantem que o modelo obedeça; revisão humana obrigatória |
| Dados enviados à IA | pessoa digita contato durante a conversa | alto / média | coleta formal depois da triagem e filtro de padrões óbvios; `controllers/chat_controller.py` | filtro não identifica todos os nomes ou telefones. Não usar com dados reais até definir e implementar controle eficaz e avaliar o provedor (P7) |
| Segredos | commit ou log de credenciais | alto / média | `.gitignore`, `.env.example` sem segredo, token apenas em header | proteção depende também de infraestrutura e de revisão operacional |
| Banco | perda de dados | alto / média | backup testado pelo operador; exemplo abaixo | restauração e retenção devem ser testadas pela empresa |
| Dados pessoais | coleta ou retenção excessiva | alto / média | aceite obrigatório com data, relatório sem histórico, transação; `validators/solicitacao_validator.py` | exclusão por API e política de retenção não implementadas; tratamento deve ser definido pela empresa |

Exemplo de backup: `pg_dump -U postgres -Fc -f ecocaixas.backup ecocaixas`. Armazene o arquivo protegido, fora do Git, e teste a restauração em banco isolado. A migration de desenvolvimento é destrutiva e não deve ser aplicada a dados reais.
