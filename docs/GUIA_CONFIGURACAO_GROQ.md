# Configuração da GroqCloud

## Conta, chave e modelo

1. Acesse o [console da GroqCloud](https://console.groq.com/) e crie a conta ou entre
   na organização autorizada para o projeto.
2. Abra [API Keys](https://console.groq.com/keys) e gere uma chave para o backend.
   Guarde-a no gerenciador de segredos ou na configuração privada do ambiente.
   Não coloque a chave no front-end, Git, prompt, logs ou documentação.
3. Confira os modelos disponíveis na sua conta e a
   [lista oficial](https://console.groq.com/docs/models). O exemplo usa
   `openai/gpt-oss-20b`; trocar `AI_MODEL` não exige alterar funções Python.

## Variáveis

O `.env.example` foi configurado com `AI_ENABLED=true` conforme a solicitação,
mas `AI_API_KEY` fica vazio. Antes de iniciar, preencha uma chave real em `.env`
ou use `AI_ENABLED=false`. Não copie literalmente `SUA_CHAVE_DA_GROQ`.

```dotenv
AI_ENABLED=true
AI_PROVIDER=openai_compatible
AI_ALLOWED_HOSTS=api.groq.com
AI_API_BASE_URL=https://api.groq.com/openai/v1
AI_API_URL=https://api.groq.com/openai/v1/chat/completions
AI_API_KEY=
AI_MODEL=openai/gpt-oss-20b
AI_TEMPERATURE=0.5
AI_MAX_TOKENS=1000
AI_TIMEOUT_SECONDS=20
AI_MAX_RETRIES=1
AI_RESPONSE_FORMAT=json_object
PRIVACY_FILTER_ENABLED=true
CHAT_MAX_MESSAGES=8
CHAT_SESSION_TTL_MINUTES=30
CHAT_PROCESSING_LEASE_SECONDS=90
CHAT_EARLY_HANDOFF_ENABLED=true
CHAT_CONTACT_STAGE=before_ai
```

`AI_API_URL` prevalece sobre a URL base. Para a Groq, `AI_MAX_TOKENS` é transmitido
como `max_completion_tokens`. Temperatura, limite de tokens e modelo permanecem
configuráveis. `json_object` não garante aderência ao schema, por isso o backend
valida o JSON e permite uma nova tentativa por padrão.
Consulte a [referência oficial de parâmetros](https://console.groq.com/docs/api-reference)
e a [documentação de JSON](https://console.groq.com/docs/structured-outputs).

Preserve `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `CRON_SECRET` e as demais
variáveis do projeto. Não altere o provedor PostgreSQL. Em produção/preview,
o backend exige TLS com `sslmode=verify-full` ou `verify-ca` e segredo JWT forte.

## Testar localmente

No PowerShell, a partir da raiz do repositório:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edite .env: banco, JWT e chave privada; ou AI_ENABLED=false para operar sem IA.
$env:DEBUG = "false"
python -m uvicorn main:app --reload
```

Não sobrescreva um `.env` já configurado. Variáveis do processo prevalecem sobre
o arquivo. `/api/health` valida disponibilidade HTTP, não conexão com Groq.
`/api/health/ready` exige autenticação e verifica o banco.

Os testes comuns não consomem créditos:

```powershell
python -m pytest -q
```

Para testar também SQL, concorrência e persistência, configure banco **exclusivo
de teste**, cujo nome termine em `_test`, conforme o README:

```powershell
$env:TEST_DATABASE_URL = "postgresql://USUARIO@127.0.0.1:55439/humanize_test"
$env:HUMANIZE_TEST_DATABASE = "1"
python -m pytest -q
```

Somente para executar uma chamada real, com a chave já configurada e IA ativa:

```powershell
$env:RUN_GROQ_LIVE_TESTS = "1"
python -m pytest tests/test_groq_live.py -q
Remove-Item Env:RUN_GROQ_LIVE_TESTS
```

Esse teste pode consumir créditos e usa mensagem fictícia com catálogo vazio.
Ele verifica integração/JSON e ausência de sugestões fora do contexto; não substitui
a avaliação conversacional com os produtos reais. Para essa avaliação, crie uma
sessão, aceite o aviso, preencha contato fictício e envie perguntas comerciais com
chaves idempotentes. Consulte o fluxo em `CONTRATO_API.md`.

## Habilitar na Vercel

1. No projeto correto, abra Settings → Environment Variables e configure as
   variáveis acima nos ambientes desejados. Use o mecanismo privado para a chave.
2. Mantenha as variáveis existentes de banco/JWT/CORS/limpeza e as variáveis de
   sistema da Vercel. Preencha `AI_API_KEY` real e habilite `AI_ENABLED=true`.
3. Quando autorizado, faça um novo deploy para aplicar configuração e código.
   Nenhum deploy ou push foi executado nesta implementação.
4. Confira a inclusão dos arquivos `src/prompts/**` no pacote e a duração de
   60 segundos em `vercel.json`. Os prompts são lidos sem armazenamento gravável.
5. Verifique health, acesso ao banco e uma sessão completa com dados fictícios.
   Observe os logs `chamada_ia`: sucesso, status, latência e consumo de tokens.
6. Confirme o envio e confira o relatório no painel. Simule indisponibilidade com
   IA desligada e confira a opção de encaminhamento humano.

O pacote segue o [runtime Python da Vercel](https://vercel.com/docs/functions/runtimes/python).
As migrações existentes e a limpeza agendada continuam necessárias; esta mudança
não adiciona migrations nem altera produção automaticamente.

## Manutenção de comportamento e produtos

Edite os Markdown de `src/prompts/` para ajustar tom, limites e regras. Em
`exemplos_atendimento.json`, mantenha `termos`, `cliente` e `assistente`, com o
JSON completo do contrato. Use exemplos fictícios, sem preços ou slugs inventados.
Reinicie a aplicação ou faça novo deploy autorizado após mudanças nesses arquivos.

Atualize produtos pelas rotas administrativas já existentes ou pelo procedimento
de importação aprovado do projeto. A próxima consulta usa o catálogo ativo do
PostgreSQL. Não é necessário retreinar pesos, editar prompts para cadastrar
produtos ou reiniciar para refletir alterações comerciais.

## Diagnóstico e pendências

| Sintoma | Verificação |
|---|---|
| Aplicação não inicia com IA ativa | Chave/modelo/URL/allowlist e filtro; marcador de chave é rejeitado |
| 401/403 no log de chamada | Chave e permissão do projeto; não há retry automático |
| 400/404 | Modelo/parametrização disponíveis; não há retry automático |
| 429 | Limites da conta; backend limita tentativas e respeita a espera numérica |
| 503 IA_INDISPONIVEL | Timeout, conteúdo inválido, provedor ou catálogo alterado; ofereça humano |
| 503 BANCO_INDISPONIVEL | Conectividade, TLS e disponibilidade PostgreSQL |
| 422 DADOS_PESSOAIS | Reformule a mensagem sem informações pessoais |
| Muitos JSONs incompletos | Avalie modelo e limite de geração; o backend rejeita truncamento |
| Busca vazia | Produtos ativos, aplicações associadas e descrições técnicas suficientes |

Ainda é necessário configurar a chave real, validar a nomenclatura e aplicações
do catálogo comercial e avaliar respostas reais em ambiente de homologação.
O filtro é heurístico e requer revisão de riscos de privacidade, retenção do
provedor e validação humana das decisões técnicas. Consulte `INTELIGENCIA_ARTIFICIAL.md`.


## Diagnostico de chamadas HTTP 200 sem resposta aceita

HTTP 200 confirma somente o transporte; a aplicacao ainda valida `finish_reason`,
conteudo nao vazio, JSON, tipos/limites Pydantic, privacidade e referencias do RAG.
O log `chamada_ia` registra agora uma categoria fixa em `motivo`, sem corpo, prompt,
chave ou mensagem do provedor. GPT-OSS usa `reasoning_effort=low` para deixar mais
do limite de completion disponivel para JSON visivel. Se `finish_reason=length`,
a unica repeticao aumenta `max_completion_tokens` ate o limite de 8192. Respostas
parciais ainda passam pela validacao rigorosa e continuam sendo rejeitadas se nao
forem seguras ou completas. Uma triagem com campos opcionais omitidos recebe os
padroes tipados do modelo Pydantic; campos desconhecidos ou mal tipados seguem
rejeitados.

`POST /api/chat/sessoes/{id}/encaminhar` e pedidos explicitos de atendimento
humano funcionam sem a chamada Groq. Em caso de `503 IA_INDISPONIVEL`, apresente a
opcao de encaminhamento.


Para GPT-OSS, o backend usa reasoning_effort=low e, no modo JSON, include_reasoning=false.
As instrucoes do backend seguem em mensagem user. O historico do cliente e enviado
separadamente e limitado as seis mensagens mais recentes. Nao ha variaveis novas
necessarias na Vercel.
