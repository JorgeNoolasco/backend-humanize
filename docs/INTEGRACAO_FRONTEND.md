# Integração com o front-end

Nenhum arquivo de front-end foi alterado. Mudanças obrigatórias: criar sessão, guardar credencial sem expor em URL, mandar `X-Session-Token` nas operações do chat, executar o consentimento e a coleta conforme `etapa`, usar `mensagens_restantes` do servidor e encaminhar para contato quando a IA falhar. O endpoint antigo de mensagem foi desativado (410). No POST de solicitação use `Idempotency-Key` aleatória estável para o mesmo envio, `consentimento_dados` booleano true e credenciais da sessão quando houver conversa. O contato coletado na sessão é reutilizado; não solicite nome e telefone novamente. Caso queira corrigi-los, envie `PUT /api/chat/sessoes/{id}/contato` antes de finalizar. Consulte `CONTRATO_API.md` e OpenAPI para os modelos. Isso é uma mudança incompatível com o contrato antigo; não foi validado contra o código do front-end, que não estava neste repositório.

A apresentação pode agrupar `aguardando_cliente` como “Em atendimento” sem alterar o status persistido. Renderize mensagens da IA exclusivamente como texto, nunca HTML. O filtro não é infalível, e o texto da política de privacidade e o canal alternativo precisam de aprovação da equipe. Dados inseridos no contato são enviados novamente no pedido final pelo contrato atual.

## Detalhe e contadores do painel

Consulte `GET /api/solicitacoes/contagem` e `GET /api/solicitacoes/{id}` com o token do funcionário. Os dados do contato e o link estão em `contato`, a decisão humana em `atendimento`, e os produtos e pendências em `relatorio`. Verifique `relatorio=null`, aplicação ou contato legado sem valor e número de WhatsApp inválido antes de exibir ações. Para compatibilidade o detalhe mantém os campos antigos no topo e o link antigo, porém `relatorio.aplicacao` agora é um objeto: leitores do slug antigo precisam usar `relatorio.aplicacao_slug`. Apresente a circulação com rótulo amigável e use os identificadores reais dos produtos fornecidos pelo backend.


Cada mensagem de IA também deve receber um `Idempotency-Key` único e estável em reenvios, ou não haverá deduplicação das tentativas. Uma resposta 409 `CHAT_OCUPADO` indica processamento em andamento; aguarde ou ofereça encaminhamento humano. O encaminhamento cancela a reserva lógica e impede que a resposta tardia altere o estado. Se a IA falhar, a conversa e o contato permanecem disponíveis para encaminhamento.
