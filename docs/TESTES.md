# Evidências de testes

Execução local no Windows, Python 3.13.14, com PostgreSQL 17 em instância isolada e `TEST_DATABASE_URL` apontando para `ecocaixas_test`:

```text
python -m pytest -q --cov=src --cov-report=term
18 passed, 1 warning in 4.15s
TOTAL 747 statements, 102 missed, 86% coverage
```

| Caso | Esperado | Obtido | Evidência | Correção |
|---|---|---|---|---|
| Configuração, erros, headers | rejeitar segredo fraco e usar erro padronizado | aprovado | `tests/test_infra.py` | pool não abre na importação |
| Login e limite | autenticar sem expor hash; bloquear tentativas | aprovado | `tests/test_auth.py` | comparação com hash fictício |
| Catálogo | comparar IDs válidos; rejeitar imagem insegura, busca literal e SQL injection | aprovado | `tests/test_catalogo.py`, `tests/test_integracao.py` | validação e parâmetros SQL |
| Solicitação e WhatsApp | exigir aceite/telefone e usar número do cliente | aprovado | `tests/test_solicitacoes.py`, `tests/test_integracao.py` | aceite e vínculo em transação |
| Chat | encaminhar saída inválida, preço e oitava pergunta; remover ID inexistente | aprovado com IA simulada | `tests/test_chat.py` | validação discriminada e fallback |
| Fluxo principal | catálogo, chat simulado, criação, login, lista, detalhe e PATCH | aprovado com PostgreSQL | `tests/test_integracao.py` | fluxo alinhado ao contrato |
| Schema, migration e seed | aplicar esquema legado, migrar e rodar seed duas vezes | comandos `psql` concluíram sem erro | banco isolado `ecocaixas_migration_test` | migração exclusivamente de desenvolvimento |
| Uvicorn, health e docs | servidor inicia e rotas respondem | `/health` retornou ok, `/docs` 200 e catálogo retornou produtos usando PostgreSQL isolado | execução local Uvicorn | credenciais do serviço padrão não foram configuradas |

A cobertura não prova segurança nem conformidade completa. Não foram cobertos todos os casos exigidos: concorrência, perfis/responsáveis em todas as combinações, todas as operações CRUD e vários erros 4xx/500. Revisar e completar antes de uso com dados reais. O aviso é de depreciação do TestClient da versão instalada de Starlette.
