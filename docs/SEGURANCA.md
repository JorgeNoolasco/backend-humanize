# Matriz de riscos

| Ativo | Ameaça | Impacto/probabilidade | Controle e evidência | Risco residual |
|---|---|---|---|---|
| Painel | acesso indevido | alto/média | JWT, perfil atualizado no banco; `middlewares/autenticar.py`, `test_auth.py` | token permanece válido até expirar; logout é sem estado |
| Sessão | sequestro ou adivinhação | alto/média | UUID, token aleatório, hash e comparação constante; `sessao_service.py`, `test_sessoes.py` | roubo do token dá acesso enquanto ativo; front deve protegê-lo |
| Banco | SQL injection | alto/média | consultas parametrizadas e teste de busca; repositories | novas consultas exigem revisão |
| Interface | XSS | alto/média | JSON, nosniff, validação de imagem; `test_catalogo.py` | front deve usar `textContent` |
| Contas | força bruta | alto/média | Argon2 e limite em memória; `test_auth.py` | limite é por processo e pode ser contornado distribuindo origens |
| IA | abuso/custo | médio/alta | limites, semáforo e oito turnos; `limite_chat.py`, `sessao_service.py` | limites em memória não são compartilhados entre processos |
| IA | prompt injection e vazamento | alto/média | texto do cliente separado do system, canário e filtro; `test_sessoes.py` | nenhuma guarda garante obediência ou detecta toda revelação |
| Relatório | medida inventada | alto/média | números confrontados com mensagens do cliente e faixa; `relatorio_service.py`, `test_sessoes.py` | número mencionado pode referir-se a outro objeto ou eixo; validação técnica humana permanece necessária |
| Dados pessoais | dados enviados ao provedor | alto/alta | coleta formal no fim e bloqueio de padrões conhecidos; `chat_service.py` | nomes, telefones e outros dados livres não são identificáveis com garantia; não usar dados reais até avaliação e controle adequado. Ver termos do provedor: planos gratuitos podem tratar dados de modo diferente |
| Segredos | exposição em código ou logs | alto/média | `.gitignore`, token de sessão só como hash, chave no cabeçalho; acesso Uvicorn desativado | operadores e infraestrutura externa também precisam proteger logs e segredos |
| Dados | perda ou retenção excessiva | alto/média | limpeza no vencimento e rotina agendável; `scripts/limpar_sessoes.py` | dados podem continuar em WAL/backups; retenção e restauração exigem política operacional |
| LGPD | falta de consentimento ou exclusão | alto/média | aceite obrigatório com data, descarte e minimização; `test_sessoes.py` | endpoint de exclusão do pedido não foi implementado; política de retenção depende da empresa |

Backup de exemplo: `pg_dump -U postgres -Fc -f ecocaixas.backup ecocaixas`. Proteja o arquivo fora do Git e teste a restauração em banco isolado. A migration fornecida é apenas para desenvolvimento e destrutiva.
