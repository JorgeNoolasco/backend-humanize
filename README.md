# EcoCaixas — backend v0.2

API FastAPI/PostgreSQL para catálogo, solicitação e atendimento humano. Por proteção de privacidade, a triagem conversacional externa está desativada e o chat encaminha para um atendente. O seed contém somente produtos `[DEMO]`; não representa o catálogo da empresa. O contexto da conversa é temporário e é apagado ao finalizar, descartar ou expirar.

O objetivo é organizar a necessidade relatada pelo cliente e entregá-la a um atendente humano para continuidade pelo WhatsApp. A IA não substitui uma avaliação técnica nem realiza orçamento. A stack principal usa Python 3.11+, FastAPI, Pydantic v2, PostgreSQL com Psycopg 3, HTTPX, PyJWT, Argon2 e Pytest.

## Arquitetura e diretórios

O front-end consome o FastAPI; os controladores chamam serviços Python, que consultam repositórios PostgreSQL. O motor de IA anterior está preservado para evolução e testes isolados, mas as rotas não enviam mensagens ao provedor. Os relatórios e solicitações são disponibilizados ao painel do atendente.

| Diretório | Responsabilidade |
|---|---|
| `src/config` | Configuração e pool de conexões |
| `src/routes`, `src/controllers` | Rotas HTTP e entrada dos fluxos |
| `src/services` | Triagem, regras de sessão, IA, segurança e atendimento |
| `src/repositories` | Consultas e transações PostgreSQL |
| `src/validators`, `src/middlewares`, `src/utils` | Validação, autenticação, limites e utilitários |
| `database` | Esquema, seed de demonstração e migration de desenvolvimento |
| `scripts` | Administração e limpeza de sessões |
| `tests`, `docs` | Testes automatizados e documentação técnica |

## Organização das branches

As branches abaixo apontam para marcos existentes do histórico, em ordem de dependência. Cada marco inclui os commits anteriores; não representa uma funcionalidade isolada pronta para implantação. A branch `main` deve conter a versão integrada após a revisão. As branches históricas não são recomendações de segurança nem de implantação.

| Branch | Marco do desenvolvimento |
|---|---|
| `feature/foundation` | Configuração, banco e infraestrutura inicial |
| `feature/catalog` | Catálogo, filtros e administração de produtos |
| `feature/authentication` | Login, sessão JWT e permissões |
| `feature/requests` | Solicitações, relatórios e link WhatsApp |
| `feature/chat-v1` | Triagem inicial e compatibilidade do chat |
| `feature/chat-sessions` | Sessões temporárias e token de acesso |
| `feature/conversational-chat` | Motor de turnos e guardas da IA |
| `feature/chat-finalization` | Relatório v2 e finalização transacional |
| `feature/chat-compatibility` | Adaptador stateless para o contrato v0.1 |
| `feature/testing` | Testes de concorrência e guardas |
| `feature/security` | Regras adicionais para arquivos sensíveis locais |
| `docs/documentation` | Documentação integrada e orientações de execução |
| `docs/annotated-backend` | Comentários da implementação atual e documentação das estruturas SQL |
| `feature/privacy-handoff` | Encaminhamento sem envio de texto à IA e resumo local limitado |

O histórico anterior foi mantido como estava, inclusive mensagens já existentes em português. Commits posteriores seguem Conventional Commits em inglês.

**Estado do chat:** as duas rotas de chat encaminham ao atendente sem chamar o provedor externo, pois um filtro de texto livre não garante a detecção de todos os dados pessoais. A triagem local registra apenas uma possível categoria a confirmar, sem copiar as mensagens para o relatório. Informações como medidas e local devem ser obtidas pelo atendente. O contexto temporário ainda contém as mensagens até a finalização, descarte ou expiração. Consulte [segurança](docs/SEGURANCA.md).

## Instalação no Windows / PowerShell

1. Na raiz do backend, crie e ative o ambiente Python 3.11+:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Instale as dependências:

```powershell
python -m pip install -r requirements-dev.txt
```

3. Instale o PostgreSQL e inicie o serviço. Ajuste o PATH para a versão instalada:

```powershell
$env:Path += ";C:\Program Files\PostgreSQL\17\bin"
```

4. Crie bancos separados para a aplicação e os testes. A senha fica apenas na sessão:

```powershell
$pgSenha = Read-Host 'Senha PostgreSQL' -AsSecureString
$env:PGPASSWORD = [System.Net.NetworkCredential]::new('', $pgSenha).Password
createdb -U postgres ecocaixas
createdb -U postgres ecocaixas_test
```

5. Prepare o banco vazio:

```powershell
psql -U postgres -d ecocaixas -v ON_ERROR_STOP=1 -f database/schema.sql
psql -U postgres -d ecocaixas -v ON_ERROR_STOP=1 -f database/seed.sql
```

A migration `database/migrations/001_alinhar_contrato.sql` é **destrutiva e apenas para desenvolvimento**: descarta solicitações, relatórios e conversas do esquema original. Não use com dados reais.

6. Copie e preencha a configuração. Senhas com caracteres especiais precisam de codificação de URL em `DATABASE_URL`. Gere um segredo único por ambiente:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Preencha `DATABASE_URL`, `TEST_DATABASE_URL` e `JWT_SECRET`. As variáveis de IA permanecem no exemplo para desenvolvimento futuro; configurá-las não ativa o envio de mensagens ao provedor.

7. Crie o primeiro administrador, com senha digitada sem eco:

```powershell
python -m scripts.criar_admin
```

8. Inicie o servidor:

```powershell
uvicorn src.app:app --reload
```

9. Abra http://localhost:8000/docs. `/health` verifica o processo HTTP, não a saúde do banco.

10. Execute os testes:

```powershell
python -m pytest -q --cov=src --cov-report=term
```

`TEST_DATABASE_URL` deve apontar para um banco isolado cujo nome contenha `test`: os testes removem e recriam tabelas nele. Sem essa variável, testes de banco são ignorados. Ao terminar a configuração, remova a senha da sessão: `Remove-Item Env:PGPASSWORD`.

11. Exemplo de fluxo com encaminhamento ao atendente:

```powershell
$api = 'http://localhost:8000/api'
$sessao = Invoke-RestMethod -Method Post "$api/chat/sessoes"
$cabecalho = @{ 'X-Sessao-Token' = $sessao.token }
$mensagem = @{ conteudo = 'Preciso de uma caixa para drenagem' } | ConvertTo-Json
Invoke-RestMethod -Method Post "$api/chat/sessoes/$($sessao.sessao_id)/mensagens" -Headers $cabecalho -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($mensagem))
$fim = @{ nome_cliente='Cliente de demonstração'; telefone='31900000000'; aceite_lgpd=$true } | ConvertTo-Json
$pedido = Invoke-RestMethod -Method Post "$api/chat/sessoes/$($sessao.sessao_id)/finalizar" -Headers $cabecalho -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($fim))
$emailAdmin = Read-Host 'E-mail do administrador'
$senhaAdmin = Read-Host 'Senha do administrador' -AsSecureString
$login = @{ email=$emailAdmin; senha=[System.Net.NetworkCredential]::new('', $senhaAdmin).Password } | ConvertTo-Json
$usuario = Invoke-RestMethod -Method Post "$api/auth/login" -ContentType 'application/json' -Body $login
Invoke-RestMethod "$api/solicitacoes/$($pedido.id)/relatorio" -Headers @{ Authorization="Bearer $($usuario.access_token)" }
```

## Rotas

Prefixo `/api`. O contrato completo e exemplos estão em [CONTRATO_V0_2.md](docs/CONTRATO_V0_2.md).

| Rotas | Acesso |
|---|---|
| GET `/aplicacoes`, `/categorias`, `/produtos`, `/produtos/{id}`, `/produtos/comparar` | público |
| POST `/chat/sessoes` | público; devolve token da sessão uma única vez |
| POST `/chat/sessoes/{id}/mensagens`, GET `/chat/sessoes/{id}/status`, POST `/chat/sessoes/{id}/finalizar` | `X-Sessao-Token` |
| POST `/chat`, `/solicitacoes`, `/auth/login` | público; os dois primeiros mantêm compatibilidade v0.1 |
| GET `/auth/me`, POST `/auth/logout` | JWT Bearer |
| GET `/solicitacoes`, `/solicitacoes/{id}`, `/solicitacoes/{id}/relatorio`, `/solicitacoes/{id}/whatsapp`; PATCH `/solicitacoes/{id}` e `/status` | funcionário ou admin |
| POST/PUT/DELETE de produtos; POST/PUT de categorias; GET/POST/PATCH de usuários | admin |

O login retorna token Bearer com prazo de validade; logout não revoga o token. Os limites por IP são em memória e por processo; para múltiplas instâncias é necessária proteção compartilhada na infraestrutura. As sessões ficam no PostgreSQL. O limite de mensagens e a atualização do contexto são serializados por bloqueio da linha.

## Sessões, configuração e operação

As variáveis estão documentadas em `.env.example`: conexão e segredo JWT; endpoint, modelo, chave, tempo e concorrência de IA; saudação, expiração, retenção e limites de sessão; login, solicitações, CORS, WhatsApp e Swagger. Não coloque segredos no Git.

O backend limpa sessões vencidas ao criar uma nova. Agende também `python -m scripts.limpar_sessoes` pelo Agendador de Tarefas do Windows, usando o Python da `.venv` e a raiz do backend como diretório de início. Backups e WAL podem manter cópias históricas, portanto a retenção deve abranger também esses artefatos.

Em produção, crie um usuário PostgreSQL exclusivo para a API: conceda `CONNECT` ao banco, `USAGE` no schema, `SELECT/INSERT/UPDATE/DELETE` nas tabelas necessárias e `USAGE/SELECT` nas sequências; não conceda `CREATE` ou outros privilégios DDL. A execução de schema/migration deve usar uma identidade separada. Revise as permissões exatas conforme o deploy.

O front-end deve renderizar o texto com `textContent`, nunca interpretar a resposta como HTML. O token da sessão é uma credencial: mantenha-o fora de URLs e logs. `/chat` legado continua stateless e retorna o formato v0.1; o relatório consultado pelo funcionário passou a v0.2.

## Problemas comuns

- `JWT_SECRET` inválido: gere um segredo aleatório com pelo menos 32 caracteres.
- Erro ao conectar ao banco: confira serviço, porta, usuário, senha e URL.
- `psql` não encontrado: ajuste o PATH conforme a etapa 3.
- Chat retorna `origem: sistema`: o encaminhamento ao atendente é o comportamento atual. A finalização continua disponível.
- Sessão 404: confira ID e `X-Sessao-Token`; sessão vencida retorna 410.
- A lista de testes mostra `skipped`: configure um banco de teste isolado na variável indicada acima.
