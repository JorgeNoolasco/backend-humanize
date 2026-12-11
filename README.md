# EcoCaixas Backend — Python + PostgreSQL

Backend inicial do MVP usando Python 3.11+, FastAPI e PostgreSQL.

## Instalação (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edite `.env` com a URL do PostgreSQL e um `JWT_SECRET` forte. Nunca envie o `.env` ao Git.

## Banco de dados

Crie o banco `ecocaixas` e execute:

```bash
psql -U postgres -d ecocaixas -f database/schema.sql
psql -U postgres -d ecocaixas -f database/seed.sql
```

Também é possível executar os dois SQLs pelo pgAdmin.

## Executar

```bash
uvicorn src.app:app --reload
```

API: http://localhost:8000  
Swagger: http://localhost:8000/docs  
Saúde: http://localhost:8000/health

## Rotas previstas

- GET `/api/catalogo/aplicacoes`
- GET `/api/catalogo/categorias`
- GET `/api/catalogo/produtos`
- GET `/api/catalogo/comparar?ids=1&ids=2`
- POST `/api/chat/mensagens`
- POST `/api/solicitacoes`
- GET `/api/solicitacoes` (autenticado)
- GET `/api/solicitacoes/{id}` (autenticado)
- POST `/api/auth/login`
- POST/PUT `/api/admin/produtos`
- POST `/api/admin/categorias`
- POST `/api/admin/usuarios`

## Observações de implementação

- O schema possui 8 tabelas: usuarios, aplicacoes, categorias, produtos, produto_aplicacoes, solicitacoes, mensagens e relatorios.
- O seed usa apenas registros fictícios. Ele não cria senha padrão de administrador.
- O endpoint de chat é uma base inicial; ainda falta persistir o histórico e o relatório na solicitação.
- O limitador atual fica em memória e serve para desenvolvimento em uma única instância. Em produção, use Redis ou solução compartilhada.
- A API de IA deve ser compatível com Chat Completions e retornar JSON no formato descrito no prompt. Ajuste ao provedor escolhido.
- Revise autorização por funcionário, retenção dos dados, política de privacidade, CORS e controles LGPD antes de publicar.


## Criar o primeiro administrador

Depois de configurar `.env` e criar as tabelas:

```bash
python -m scripts.criar_admin
```

A senha é solicitada no terminal e armazenada como hash Argon2. Não existe senha padrão no projeto.
