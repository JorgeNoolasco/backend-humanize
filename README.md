# Humanize — backend

API em Python/FastAPI e PostgreSQL no Supabase para o cat?logo e o encaminhamento comercial. O cat?logo real da ECOCAIXAS est? em `database/catalogo.sql` e deve ser aplicado ap?s as migrations. Consulte `docs/DEPLOY_VERCEL.md` para configurar o ambiente publicado e `docs/RELATORIO_CORRECOES_BACKEND.md` para o hist?rico de privacidade e valida??o.

## Windows / PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Defina DATABASE_URL, JWT_SECRET e AI_API_KEY (ou AI_ENABLED=false) em .env.
# Nunca versione esse arquivo.
python -m scripts.migrar_banco
python -m scripts.criar_admin
uvicorn main:app --reload
python -m pytest -q
```

A variável de processo tem precedência sobre `.env` (inclusive `DEBUG`). A chave JWT deve ter pelo menos 32 caracteres aleatórios mesmo em desenvolvimento. A configuração de produção e preview exige URL de banco, `sslmode=verify-full` ou `verify-ca`, segredo forte e debug desligado. Use CA confiável. Não use o banco de produção nos testes. `database/seed.sql` contém dados fictícios somente para desenvolvimento e depende das migrações; nunca o execute em produção.

`GET /api/health` verifica a API. OpenAPI fica em `/openapi.json` e Swagger em `/docs`; `DOCS_ENABLED=false` desabilita ambos. `GET /api/health/ready` exige autenticação e consulta o banco. O catálogo real da ECOCAIXAS está em [database/catalogo.sql](database/catalogo.sql); aplique-o depois das migrations e não execute `database/seed.sql` nesse banco. Mais detalhes em `docs/CONTRATO_API.md`, `docs/INTEGRACAO_FRONTEND.md` e `docs/DEPLOY_VERCEL.md`.

## Carga do catálogo ECOCAIXAS

Após aplicar as migrações, execute o arquivo com `psql` usando a URL direta do banco de destino na variável de processo `DATABASE_URL_UNPOOLED`.

```powershell
psql --dbname $env:DATABASE_URL_UNPOOLED --set ON_ERROR_STOP=1 --file database/catalogo.sql
```

A carga inicial traz 3 categorias, 4 aplicações e 20 produtos. Use `database/catalogo.sql` como carga inicial deste banco. Reaplicar o arquivo atualiza os dados e as associações dos produtos incluídos, preservando sua visibilidade. Reserve `database/seed.sql` para um banco de demonstração separado.

## Testes com PostgreSQL isolado

Use um servidor e banco exclusivos para testes; não aponte para Supabase de produção. O nome do banco deve terminar em `_test`. O teste cria e remove schemas próprios. Por exemplo, depois de criar o banco isolado e ativar a virtualenv:

```powershell
$env:TEST_DATABASE_URL = "postgresql://USUARIO@127.0.0.1:55439/humanize_test"
$env:HUMANIZE_TEST_DATABASE = "1"
$env:DEBUG = "false"
python -m pytest -q
```

Sem essas variáveis, os testes de PostgreSQL são ignorados. Consulte `docs/DEPLOY_VERCEL.md` para Supabase, TLS, RLS e papéis.

## Auditoria V2

As rotas ficam em `src/routes.py`; `/health` permanece como compatibilidade. O chat usa reserva com prazo em `chat_operacoes`, sem manter conexão PostgreSQL enquanto chama o provedor. Para evitar reenvios duplicados, envie `Idempotency-Key` também nas mensagens. O contato já coletado na sessão é reutilizado ao registrar solicitação. Veja detalhes em `docs/CONTRATO_API.md`.

Antes de usar dados reais, aplique migrations com papel de manutenção, configure o papel dedicado, RLS e limpeza física agendada conforme `docs/CONFIGURACAO_SUPABASE.md`; confirme essas etapas no projeto. Na Vercel defina as variáveis de sistema e confirme o `maxDuration=60` de `vercel.json`. Sem configuração, a IA fica desativada; o `.env.example` apresenta Groq ativa e exige preencher uma chave real ou mudar `AI_ENABLED=false`.

O RAG consulta produtos ativos diretamente no PostgreSQL. Configuração, teste real opcional e implantação estão em [GUIA_CONFIGURACAO_GROQ.md](docs/GUIA_CONFIGURACAO_GROQ.md); arquitetura, prompts e limitações em [INTELIGENCIA_ARTIFICIAL.md](docs/INTELIGENCIA_ARTIFICIAL.md).

## Organização e estilo do código

As rotas estão em `src/routes.py`. Os controladores encaminham as requisições aos serviços, os repositórios concentram o acesso ao PostgreSQL e os validadores descrevem os dados aceitos. As migrações e os scripts de permissões ficam em `database/`. Comentários e docstrings explicam as decisões relevantes em cada camada.

Para verificar a apresentação, com Black e Ruff disponíveis no ambiente de desenvolvimento, execute `python -m black --check main.py src scripts tests` e `python -m ruff check --isolated --select E4,E7,E9,F main.py src scripts tests`. As regras selecionadas verificam erros básicos de sintaxe e nomes; outras regras de lint podem exigir avaliação específica do projeto.


Para operacao manual de migrations no Neon, consulte `docs/MIGRACOES_NEON.md` e `database/verificar_schema_neon.sql`. Os controles e limites de privacidade estao descritos em `docs/SEGURANCA.md`.
