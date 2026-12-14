# EcoCaixas — backend

API de triagem com FastAPI, PostgreSQL e Python 3.11+. O catálogo fornecido é fictício e está identificado como `[DEMO]`. A conversa não é persistida; a aplicação registra apenas o relatório e os dados de contato informados após o aceite.

## Execução no Windows / PowerShell

1. Na raiz do repositório, crie e ative o ambiente:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Instale as dependências:

```powershell
python -m pip install -r requirements-dev.txt
```

3. Instale o PostgreSQL e inicie seu serviço. Ajuste o PATH para a versão instalada, por exemplo:

```powershell
$env:Path += ";C:\Program Files\PostgreSQL\17\bin"
```

4. Crie o banco de desenvolvimento e um banco separado para testes. Defina a senha do usuário PostgreSQL para a sessão, sem gravá-la em arquivos versionados:

```powershell
$pgSenha = Read-Host 'Senha PostgreSQL' -AsSecureString
$env:PGPASSWORD = [System.Net.NetworkCredential]::new('', $pgSenha).Password
createdb -U postgres ecocaixas
createdb -U postgres ecocaixas_test
```

5. Prepare o banco de desenvolvimento:

```powershell
psql -U postgres -d ecocaixas -v ON_ERROR_STOP=1 -f database/schema.sql
psql -U postgres -d ecocaixas -v ON_ERROR_STOP=1 -f database/seed.sql
```

6. Copie o modelo e edite `.env` com suas configurações. A senha deve ser codificada para uso em URL quando contiver caracteres especiais. Gere um segredo diferente por ambiente:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Defina `DATABASE_URL`, `TEST_DATABASE_URL` e `JWT_SECRET`; configure o provedor de IA quando disponível. O nome do banco de `TEST_DATABASE_URL` deve conter `test`. Não use um banco com dados reais: os testes de integração apagam todas as tabelas de dados da aplicação.

7. Crie o primeiro administrador:

```powershell
python -m scripts.criar_admin
```

8. Inicie a API:

```powershell
uvicorn src.app:app --reload
```

9. Abra http://localhost:8000/docs. O endpoint `/health` informa apenas a disponibilidade do processo, não a saúde do banco.

10. Rode os testes:

```powershell
python -m pytest -q --cov=src --cov-report=term
```

Sem `TEST_DATABASE_URL` os testes de integração são marcados como ignorados. Retire `PGPASSWORD` da sessão ao terminar: `Remove-Item Env:PGPASSWORD`.

## Rotas

Todas as rotas abaixo têm prefixo `/api`. As rotas protegidas usam `Authorization: Bearer <token>`.

| Rotas | Acesso |
|---|---|
| GET `/aplicacoes`, `/categorias`, `/produtos`, `/produtos/{id}`, `/produtos/comparar?ids=1,2` | público |
| POST `/chat`, `/solicitacoes`, `/auth/login` | público |
| POST `/auth/logout`, GET `/auth/me` | autenticado |
| GET `/solicitacoes`, `/solicitacoes/{id}`, `/solicitacoes/{id}/relatorio`, `/solicitacoes/{id}/whatsapp`; PATCH `/solicitacoes/{id}` | funcionário ou admin |
| POST `/produtos`, PUT/DELETE `/produtos/{id}`, PATCH `/produtos/{id}/status` | admin |
| POST `/categorias`, PUT `/categorias/{id}` | admin |
| GET/POST `/usuarios`, PATCH `/usuarios/{id}` | admin |

Produtos aceitam filtros `aplicacao` (slug), `categoria` (ID) e `busca`; o admin pode usar `incluir_inativos=true`. Solicitações aceitam `status`, `sob_medida`, `tipo_solicitacao`, `limite` e `deslocamento`.

## Configuração

| Variáveis | Finalidade |
|---|---|
| `APP_ENV`, `DEBUG`, `PORT`, `ENABLE_DOCS` | ambiente, depuração, porta do `src.server` e Swagger |
| `DATABASE_URL`, `TEST_DATABASE_URL` | conexão principal e banco isolado de teste |
| `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRATION_MINUTES` | segredo de pelo menos 32 caracteres, HS256 e validade |
| `AI_API_URL`, `AI_API_KEY`, `AI_MODEL` | endpoint completo Chat Completions, chave e modelo |
| `AI_TIMEOUT_SECONDS`, `AI_MAX_TOKENS`, `AI_TEMPERATURE` | limites da chamada de IA |
| `CHAT_MAX_MENSAGENS_CLIENTE`, `CHAT_RATE_LIMIT_REQUESTS`, `CHAT_RATE_LIMIT_WINDOW_SECONDS` | limite contratual de oito mensagens e antiabuso por IP |
| `LOGIN_MAX_TENTATIVAS`, `LOGIN_JANELA_MINUTOS` | limite de falhas por IP e e-mail |
| `WHATSAPP_DEFAULT_COUNTRY_CODE`, `WHATSAPP_NUMBER` | prefixo do cliente; número da empresa é opcional e não usado no link |
| `CORS_ORIGINS` | origens autorizadas, separadas por vírgulas, sem `*` |

Limites por IP são em memória e independentes em cada processo; em produção exigem armazenamento compartilhado como Redis. Não confie em `X-Forwarded-For` sem configurar e validar um proxy confiável. O front deve renderizar texto como texto (`textContent`), não como HTML. A detecção de contatos digitados antecipadamente é parcial: não garante remoção de todos os nomes ou telefones enviados durante a conversa; consulte `docs/SEGURANCA.md` antes de usar um provedor externo com dados reais.

## Problemas comuns

- `JWT_SECRET` inválido: gere um segredo aleatório de pelo menos 32 caracteres e preencha o `.env`.
- Falha de conexão: confira serviço, porta, usuário, senha, nome do banco e `DATABASE_URL`.
- `psql` não encontrado: ajuste o PATH conforme a etapa 3.
- Falha de ativação no PowerShell: confira a política de execução da sessão com `Get-ExecutionPolicy`.
- `encaminhar` no chat: configure o provedor ou confira sua disponibilidade; após duas falhas a API encaminha ao funcionário.
- Migração: `database/migrations/001_alinhar_contrato.sql` apaga solicitações, relatórios e conversas antigas e é destinada somente a desenvolvimento. Para dados reais, faça backup e planeje migração específica.
