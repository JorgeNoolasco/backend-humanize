# Progresso — contrato v0.2

- [x] Base v0.1 e tabela de sessões; configuração inicial da v2.
- [x] Catálogo e autenticação herdados da v0.1; revalidar conforme a v2.
- [x] Solicitações e relatório em formato v2; entrada pública aceita v0.1.
- [x] Sessões: token, status, expiração, limpeza e reserva de turno com teste de concorrência.
- [x] Motor, adaptador legado e testes iniciais de tentativas, promessas, canário e injeção.
- [x] Finalização transacional, descarte e eliminação do contexto.
- [x] Documentação, revisão de segurança e testes finais executados no ambiente isolado.

A branch parte da implementação v0.1. O chat passou a encaminhar ao atendente sem IA externa, pois a detecção de dados pessoais em texto livre não é garantida. O relatório usa somente rótulos locais e deve ser confirmado pelo atendente. O motor anterior permanece para evolução e testes isolados; a triagem conversacional está pendente. Os riscos e as evidências estão em `SEGURANCA.md` e `TESTES.md`. Não houve teste com provedor ou front-end reais.
