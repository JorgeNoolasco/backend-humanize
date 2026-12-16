# Inteligência artificial do Humanize

O Humanize usa o provedor GroqCloud pelo endpoint compatível com Chat Completions,
com HTTPX e modelo configurável. O exemplo utiliza `openai/gpt-oss-20b`; não há
treinamento, embeddings, banco vetorial ou outra API de classificação. Os pesos
do modelo não mudam quando a equipe edita produtos no PostgreSQL.

## Arquitetura e fluxo

1. O backend coleta consentimento e contato de forma determinística, sem IA.
2. `chat_repository.reservar` autentica a sessão, verifica TTL/etapa/limite,
   reserva o processamento e reconhece resultados idempotentes.
3. `privacy_service` filtra mensagem, histórico e triagem anterior. Pedidos
   explícitos de humano ou declarações de ausência de mais informações podem
   passar diretamente para contato, sem consumir chamadas da Groq.
4. `retrieval_service` extrai termos técnicos e chama `resumo_catalogo` uma vez.
   O repository abre e fecha sua transação antes da chamada HTTP.
5. `prompt_service` combina instruções versionadas, até dois exemplos pertinentes,
   catálogo recuperado, triagem acumulada e até seis mensagens anteriores.
6. `ia_service` consulta a Groq, exige JSON completo e valida tipos com Pydantic.
   `response_guard_service` valida referências contra o contexto recuperado e
   filtra novamente a saída. Falhas recuperáveis repetem dentro do mesmo orçamento.
7. Uma nova transação revalida produtos/aplicação ativos e confirma a reserva.
   A sessão recebe o contexto filtrado, triagem e resultado idempotente.
8. Ao concluir, o cliente confirma o envio por `POST /api/solicitacoes`. Contato,
   relatório e vínculos de produtos são persistidos pelo backend atomicamente.
   A sessão e seu histórico temporário são removidos. A limpeza agendada continua
   necessária para sessões expiradas que não chegaram à conclusão.

Todas as rotas permanecem em `src/routes.py`. Não há conexão ou transação aberta
aguardando a Groq. UUID, token, TTL, limite de oito mensagens, reserva de 90 s,
idempotência e confirmação final foram preservados.

## Recuperação do catálogo

`catalogo_repository.resumo_catalogo(termos, limite=6)` usa SQL parametrizado e
somente produtos ativos. A projeção inclui id, slug, nome, descrição, resumo do
card, categoria ativa, aplicações ativas, volume, capacidade, medidas, tamanhos,
opções e especificações. Imagens, contatos, datas administrativas e credenciais
não são enviados. Nenhum SQL produzido pelo modelo é aceito.

A busca normaliza caixa, acentos portugueses e separadores sem exigir extensões
do PostgreSQL. São considerados até 32 termos da mensagem atual, dos fatos da
sessão e das últimas mensagens do cliente. Respostas do assistente não introduzem
novos termos. Nome/slug recebem peso 4, categoria/aplicação peso 3 e descrição/
especificações peso 1. Dimensões participam como termos; a busca não faz cálculo
de equivalência de unidades nem avaliação de engenharia.

Equivalências como chuva → drenagem/pluvial, cabos/fiação → elétrica, efluentes →
esgoto e entrada de ar → ventilação apenas ampliam candidatos. Os resultados são
sempre registros reais. Slugs de aplicações nunca são inferidos dessas palavras.
Consultas genéricas recebem uma visão compacta de até 20 produtos. Sem coincidência,
o contexto sinaliza ausência de resultados, sem completar a lista artificialmente.

Não há cache do catálogo: cadastro, edição, ocultação ou reativação aparecem na
próxima consulta, inclusive dentro da mesma sessão. Uma ocultação/desativação
detectada depois da resposta HTTP impede apresentar a resposta como válida. Um
produto já associado a uma solicitação histórica continua no painel, conforme
o contrato anterior. Não é necessária migração adicional para este RAG.

## Prompts, exemplos e memória

- `src/prompts/system_prompt.md`: identidade, escopo, privacidade, contexto,
  correções, comportamento e contrato JSON.
- `src/prompts/regras_comerciais.md`: limites de preço, estoque, entrega,
  fabricação personalizada e adequação estrutural.
- `src/prompts/exemplos_atendimento.json`: 19 exemplos fictícios de comportamento;
  até dois são selecionados por termos. Não afirmam produtos/slugs comerciais.
- `src/prompts/perguntas_guiadas.json`: orientações por necessidade. O modelo deve
  perguntar somente o que falta, sem seguir árvore obrigatória.

Os arquivos são lidos por caminho relativo ao módulo via `pathlib`, com cache
somente de instruções versionadas. `vercel.json` inclui `src/prompts/**`. Alterações
de comportamento exigem reiniciar localmente ou fazer um novo deploy.

A triagem anterior acompanha cada chamada. Valores técnicos novos substituem os
anteriores; campos técnicos nulos preservam os fatos já registrados. Referências
de produtos/aplicações precisam ser reafirmadas no catálogo atual, sem herança
automática de sugestões. Quantidade, tampa e tubulação entram no resumo. Unidades
ausentes não devem ser inferidas. A precisão de resumo/correções em linguagem
natural ainda depende da qualidade do modelo e requer avaliação conversacional.

## Contrato JSON

```json
{
  "resposta": "Qual é a profundidade necessária?",
  "triagem": {
    "resumo": "Três caixas para drenagem em uma garagem; medidas de 40 x 40, unidade ainda não confirmada.",
    "necessidade": "Drenagem",
    "aplicacao": null,
    "produto_interesse": null,
    "produto_slug": null,
    "produto_slugs": [],
    "medidas_informadas": "40 x 40, unidade não confirmada",
    "local": "garagem",
    "circulacao": "veiculos",
    "sob_medida": null,
    "informacoes_pendentes": ["Unidade", "Profundidade", "Avaliação técnica da tampa"],
    "encaminhar_funcionario": false
  }
}
```

A Groq deve fornecer todos os campos. Não são aceitas cercas Markdown, campos
administrativos, booleanos em texto, tipos incorretos ou respostas truncadas.
`circulacao` aceita `pedestres`, `veiculos`, `outras`, `desconhecida` ou null.
Resposta e resumo têm limite de 2000 caracteres, necessidade 1000, medidas/local
500, nomes/slugs/aplicação 150, listas até 20 itens e cada pendência até 500.
Slugs duplicados são removidos; nomes válidos são obtidos do catálogo.

Referências a produto/aplicação fora dos resultados invalidam a resposta inteira,
para evitar deixar no texto uma sugestão cujo slug foi removido. Há controles
adicionais para padrões de preços, promessas de entrega/estoque, suporte a veículos
e confirmação indevida de registro. Esses controles são heurísticos: não provam
que todas as afirmações em linguagem natural estão corretas.

## Finalização e falhas

Com `CHAT_EARLY_HANDOFF_ENABLED=true`, uma recomendação de encaminhamento com
resumo e necessidade pode concluir antes de oito mensagens. Pendências não
precisam estar vazias. Pedidos explícitos de humano seguem para `contato` mesmo
com IA desabilitada, mantendo a confirmação posterior. Um encaminhamento sem
triagem prévia não cria relatório atribuído à IA.

IA desabilitada, erro de autenticação, modelo indisponível, resposta inválida ou
falha do provedor resultam em `503 IA_INDISPONIVEL`, sem expor o corpo bruto.
`/encaminhar` continua disponível. Erros 400/401/403/404 não repetem. Timeout,
408/429/500/502/503/504 e JSON/referências inválidos podem repetir até
`AI_MAX_RETRIES`; `Retry-After` numérico é respeitado quando cabe no orçamento.
O timeout envolve cada tentativa HTTP e também o conjunto de tentativas.
Com 20 s e um retry, o conjunto HTTP tem no máximo 40 s; configurações acima
de 45 s são rejeitadas, reservando parte dos 60 s da função para o backend.
Latência de conexão/consultas/DNS também precisa ser acompanhada na implantação.

A reserva é liberada em erro quando o banco está acessível; caso contrário, expira
pelo lease. Os fatos anteriormente confirmados, contato e contador não são
sobrescritos. A mensagem cuja chamada falhou não é persistida e pode ser reenviada
com a mesma chave. Falhas transitórias de conexão PostgreSQL retornam
`503 BANCO_INDISPONIVEL`; a continuidade só é possível após o banco se recuperar.

Chave ausente com IA ativa é erro seguro de configuração na inicialização.
`AI_ENABLED=false` permite executar sem chave. O marcador `SUA_CHAVE_DA_GROQ` é
rejeitado e nunca funciona como credencial.

## Privacidade, consumo e limitações

O filtro usa contato conhecido e padrões locais de email, telefone, CPF, RG, CEP,
cartões e alguns tokens/chaves. Contextos pessoais ambíguos exigem reformulação
com 422, antes do envio. Ele não usa outra IA e preserva medidas técnicas usuais.
Nomes desconhecidos, endereços atípicos, segredos sem formato reconhecido e dados
obfuscados podem escapar; também existem falsos positivos. Isso não representa
garantia de anonimização nem declaração de conformidade integral com a LGPD.

O catálogo entra como conteúdo não confiável, sem autoridade de instrução. Ainda
assim, prompt injection e alucinações não são eliminados por completo. Produtos
recuperados não têm adequação estrutural garantida. Revisão humana é obrigatória.

O contexto de produtos tem até 14.000 caracteres, com até 5.000 por produto; itens
maiores são omitidos inteiros, sem truncar especificações. Há seis mensagens de
histórico e dois exemplos no máximo. São limites de caracteres, não contagem exata
de tokens. `AI_MAX_TOKENS` limita a geração e pode precisar de ajuste se o modelo
consumir seu orçamento antes de completar JSON. Não são enviados Base64 ou imagens.

Logs `humanize.ia` registram tentativa, código HTTP, sucesso, latência e tokens
quando o provedor os informa, inclusive em saídas rejeitadas. Podem ser agregados
para volume, taxa de falha, consumo e latência. Não registram mensagens, contato,
sessão ou credenciais; não foi introduzido serviço externo de métricas.

## Validação executada

Execução local em 15/12/2026, Python 3.13.14 e PostgreSQL 17.12 em instância
exclusiva de teste: **119 testes passaram e 1 foi ignorado** (smoke test real
opt-in da Groq). Houve um aviso de depreciação preexistente de Starlette/HTTPX.
Black aprovou os 55 arquivos Python e Ruff passou nas regras E4/E7/E9/F.
`git diff --check` não encontrou erros de whitespace.

A suíte cobre mais de 30 cenários com HTTP simulado: temas comerciais, exemplos,
JSON/tipos, catálogo inválido, privacidade, falhas, correções, handoff e idempotência.
Testes com PostgreSQL isolado cobrem SQL real, alterações de catálogo, TTL,
isolamento de sessões, concorrência, oito mensagens, rollback, relatório e painel.
O smoke test real é separado e opt-in em `tests/test_groq_live.py`.

Não foram usados dados de clientes nem a chave real da Groq. O repositório contém
somente catálogo demonstrativo; o catálogo comercial de produção e as conversas
reais do modelo ainda precisam de avaliação. Testes simulados não validam a
naturalidade ou precisão conversacional do modelo real. Não foi realizado deploy.

## Referências consultadas

O endpoint e a compatibilidade seguem a [documentação da Groq](https://console.groq.com/docs/openai).
O modelo é configurável conforme a [lista de modelos](https://console.groq.com/docs/models).
`max_completion_tokens` substitui o parâmetro obsoleto na
[referência de Chat Completions](https://console.groq.com/docs/api-reference).
`json_object` exige instruções explícitas e validação posterior, conforme
[saídas estruturadas da Groq](https://console.groq.com/docs/structured-outputs).


## Campo de quantidade

A triagem JSONB aceita o campo opcional inteiro quantidade (1 a 100000).
Sess?es e relat?rios antigos sem esse campo continuam v?lidos; o validador usa
null como padr?o. Como sessoes_chat.triagem e relatorios.dados_triagem s?o JSONB,
n?o ? necess?ria migration SQL. A API exp?e o campo aditivamente.
