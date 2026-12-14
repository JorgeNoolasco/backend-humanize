# Execução e evidências

Execução em Windows, Python 3.13.14, PostgreSQL 17 em instância isolada, com provedor de IA simulado na fronteira do cliente HTTP:

```text
python -m pytest -q --cov=src --cov-report=term
32 passed, 1 warning in 10.79s
TOTAL 1077 statements, 93 missed, 91% coverage
```

| Caso | Esperado | Obtido | Evidência | Correção aplicada |
|---|---|---|---|---|
| Configuração e erros | segredo fraco recusado e 400/404 padronizados | aprovado | `tests/test_infra.py` | validadores e handlers |
| Senhas e login | Argon2id, limite e token sem hash | aprovado | `tests/test_auth.py`, `tests/test_infra.py` | hash e contador de falhas |
| Catálogo e funcionários | filtros, CRUD, autorização e responsável | aprovado | `tests/test_integracao.py`, `tests/test_catalogo.py` | consultas e perfis |
| Sessão | token só em hash, expiração, descarte e oito mensagens | aprovado | `tests/test_sessoes.py` | token e estado no PostgreSQL |
| Concorrência | duas requisições pela última vaga: uma aceita | aprovado: 200 e 429 | `tests/test_sessoes.py` | bloqueio de linha e reserva atômica |
| Motor | histórico no provedor simulado, números e IDs verificados | aprovado | `tests/test_sessoes.py`, `tests/test_chat.py` | catálogo limitado e guardas |
| Resposta insegura | preço, prazo, canário e JSON inválido encaminham | aprovado com IA simulada | `tests/test_sessoes.py` | duas tentativas e fallback |
| Finalização | aceite exigido; grava relatório e apaga contexto mesmo com IA indisponível | aprovado | `tests/test_sessoes.py` | transação única |
| Fluxo v2 completo | catálogo, sessão, dois turnos, finalização, login, lista, relatório, PATCH e WhatsApp | aprovado com IA simulada | `tests/test_sessoes.py` | orquestração e transação única |
| Fluxo legado | chat e solicitação v0.1 funcionam com a estrutura v2 | aprovado | `tests/test_chat.py`, `tests/test_integracao.py` | adaptador compartilhado |
| Esquema e seed | migrar esquema original e executar seed duas vezes | `psql` concluiu sem erro em banco isolado | execução local `ecocaixas_v2_migracao_test` | migration de desenvolvimento |
| Servidor | Uvicorn, health, docs e rotas principais | `/health` ok, `/docs` 200 e rotas verificadas no OpenAPI | execução local com PostgreSQL isolado | configuração de startup |

O aviso de depreciação vem do TestClient/Starlette instalado. Não houve teste com provedor de IA real, chave real ou front-end real. A cobertura não comprova segurança nem ausência de dados pessoais no texto livre. Não foram exercitadas todas as combinações de permissões, falhas de banco, códigos de erro, políticas do provedor ou concorrência de múltiplos processos. Os limites por IP são locais ao processo. A implementação mantém transação e bloqueio de linha durante a chamada da IA; isso impede perda de turno, mas pode limitar a capacidade do pool.
