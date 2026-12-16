# Seguranca e dados pessoais

Este documento descreve controles presentes no codigo. Nao constitui parecer juridico nem declaracao de conformidade integral com a LGPD.

## Controles atuais

- A autenticacao interna usa JWT assinado com HS256 e expiracao. Em cada requisicao protegida, o backend consulta se o usuario continua ativo.
- Senhas sao armazenadas como hash por `pwdlib`; as consultas de autenticacao nao devolvem o hash nas rotas publicas.
- Operacoes administrativas usam o perfil atual do banco. A listagem de equipe e restrita a admins e retorna somente `id` e `nome`; apenas admins podem atribuir responsaveis.
- SQL usa parametros separados. Campos dinamicos de PATCH sao limitados pelo modelo Pydantic.
- CORS aceita origens configuradas, sem wildcard. Rate limits sao aplicados a login, chat, criacao de sessao e solicitacao.
- Token da sessao e armazenado como hash. Sessao tem expiracao, consentimento registrado, contexto temporario e limpeza agendada.
- Chaves de API ficam em variaveis de ambiente do servidor. Logs de excecao ocultam SQL e parametros; os logs PostgreSQL registram metadados sanitizados, request ID e rota logica.
- A mensagem do cliente, historico e triagem passam pelo filtro de privacidade antes da chamada ao provedor. O RAG envia trechos do catalogo atual.

## Limites e operacao

- O filtro de dados pessoais e heuristico. Pode deixar passar informacoes pessoais que nao reconhece; nao envie dados desnecessarios e avalie os termos, retencao e local de processamento do provedor de IA.
- Prompt injection e mitigado por instrucao de sistema, validacao do JSON, verificacao do catalogo e filtros de resposta. Nenhum desses controles torna o modelo infalivel; a triagem exige validacao humana.
- A aplicacao nao persiste o historico completo do chat, mas armazena contato e triagem da solicitacao conforme o fluxo comercial. Defina retencao, acesso interno e atendimento a pedidos de titulares com apoio juridico.
- Use TLS validado, segredo JWT forte, acesso de banco com minimo privilegio, RLS/papeis conforme `docs/DEPLOY_VERCEL.md`, backup e rotacao de credenciais.
- Nao registre telefone, nome, token, senha, chave de API, URL de banco ou parametros SQL em logs. Revise logs externos e acessos de funcionarios periodicamente.

## Consentimento

A rota atual de aceite e `POST /api/chat/sessoes/{sid}/consentimento`, autenticada pelo `X-Session-Token`. Ela registra o instante e a versao do aviso antes de habilitar contato ou mensagens. A recusa encerra a sessao. `POST /api/solicitacoes` tambem exige `consentimento_dados: true` para registrar a solicitacao final. Consulte o contrato atual em `docs/CONTRATO_API.md`; nao use rotas antigas de chat.
