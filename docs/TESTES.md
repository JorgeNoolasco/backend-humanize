# Execução e evidências

Execução em Windows, Python 3.13.14 e PostgreSQL 17 em instância isolada. Os testes do motor antigo ativam esse motor apenas durante o teste e simulam o provedor; as rotas normais encaminham sem chamá-lo:

```text
python -m pytest -q --cov=src --cov-report=term
38 passed, 1 warning in 10.31s
TOTAL 1093 statements, 99 missed, 91% coverage
```

| Caso | Esperado | Obtido | Evidência | Correção aplicada |
|---|---|---|---|---|
| Configuração e erros | segredo fraco recusado e 400/404 padronizados | aprovado | `tests/test_infra.py` | validadores e handlers |
| Senhas e login | Argon2id, limite e token sem hash | aprovado | `tests/test_auth.py`, `tests/test_infra.py` | hash e contador de falhas |
| Catálogo e funcionários | filtros, CRUD, autorização e responsável | aprovado | `tests/test_integracao.py`, `tests/test_catalogo.py` | consultas e perfis |
| Sessão | token só em hash, expiração, descarte e oito mensagens | aprovado | `tests/test_sessoes.py` | token e estado no PostgreSQL |
| Concorrência | duas requisições pela última vaga: uma aceita | aprovado: 200 e 429 | `tests/test_sessoes.py` | bloqueio de linha e reserva atômica |
| Motor anterior | histórico no provedor simulado, números e IDs verificados | aprovado somente com ativação explícita no teste | `tests/test_sessoes.py`, `tests/test_chat.py` | motor preservado para evolução |
| Resposta insegura | preço, prazo, canário e JSON inválido encaminham | aprovado somente no motor anterior simulado | `tests/test_sessoes.py` | duas tentativas e fallback do motor antigo |
| Finalização | aceite exigido; grava relatório e apaga contexto mesmo com IA indisponível | aprovado | `tests/test_sessoes.py` | transação única |
| Fluxo com atendimento humano | catálogo, sessão, mensagens, finalização, login, relatório, PATCH e WhatsApp | aprovado sem IA externa; resumo local limitado | `tests/test_sessoes.py` | orquestração e transação única |
| Privacidade e resumo | nenhuma mensagem de chat chama o provedor; não copiar texto para o relatório | aprovado com exemplos sintéticos | `tests/test_sessoes.py` | encaminhamento e rótulos locais fixos |
| Fluxo legado | chat v0.1 encaminha e solicitação v0.1 funciona com a estrutura v2 | aprovado | `tests/test_sessoes.py`, `tests/test_integracao.py` | adaptador compartilhado |
| Esquema e seed | migrar esquema original e executar seed duas vezes | `psql` concluiu sem erro em banco isolado | execução local `ecocaixas_v2_migracao_test` | migration de desenvolvimento |
| Servidor | Uvicorn, health, docs e rotas principais | `/health` ok, `/docs` 200 e rotas verificadas no OpenAPI | execução local com PostgreSQL isolado | configuração de startup |

O aviso de depreciação vem do TestClient/Starlette instalado. Não houve teste com provedor de IA real, chave real ou front-end real. A cobertura não comprova segurança. Não foram exercitadas todas as combinações de permissões, falhas de banco ou concorrência de múltiplos processos. Os limites por IP são locais ao processo. A conversa externa está desativada; os testes do motor antigo não demonstram seu uso nas rotas atuais.
