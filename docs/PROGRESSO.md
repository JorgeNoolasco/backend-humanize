# Progresso — contrato v0.2

- [x] Base v0.1 e tabela de sessões; configuração inicial da v2.
- [x] Catálogo e autenticação herdados da v0.1; revalidar conforme a v2.
- [x] Solicitações e relatório em formato v2; entrada pública aceita v0.1.
- [x] Sessões: token, status, expiração, limpeza e reserva de turno com teste de concorrência.
- [x] Motor, adaptador legado e testes iniciais de tentativas, promessas, canário e injeção.
- [x] Finalização transacional, descarte e eliminação do contexto.
- [x] Documentação, revisão de segurança e testes finais executados no ambiente isolado.

A branch parte da implementação v0.1. Foram executados 32 testes com PostgreSQL isolado e IA simulada; os riscos e as pendências estão em `SEGURANCA.md` e `TESTES.md`. Não há garantia de detecção completa de dados pessoais digitados no chat, nem foi realizado teste com provedor ou front-end reais; essas condições impedem considerar o sistema pronto para dados reais.
