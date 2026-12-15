-- Reserva de processamento: uma operação por sessão, recuperável após timeout.
-- Identificador da reserva usado para impedir a confirmação de respostas antigas.
ALTER TABLE sessoes_chat ADD COLUMN IF NOT EXISTS processamento_id UUID;
-- Prazo que permite recuperar uma reserva interrompida.
ALTER TABLE sessoes_chat ADD COLUMN IF NOT EXISTS processamento_expira_em TIMESTAMPTZ;
-- Guarda operações temporárias para idempotência e é removida com a sessão.
CREATE TABLE IF NOT EXISTS chat_operacoes (
 -- Chave estrangeira da sessão; CASCADE elimina operações ao finalizar ou expirar.
 sessao_id UUID NOT NULL REFERENCES sessoes_chat(id) ON DELETE CASCADE,
 -- Hashes da chave e do conteúdo e identificador único da tentativa.
 chave_hash TEXT NOT NULL, mensagem_hash TEXT NOT NULL, processamento_id UUID NOT NULL,
 -- O CHECK restringe os estados da operação aos valores reconhecidos.
 estado TEXT NOT NULL CHECK (estado IN ('processando','concluido')),
 -- Resposta temporária para reenvios idempotentes e data da última alteração.
 resposta JSONB, atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
 -- A chave composta impede repetir a mesma chave de operação na sessão.
 PRIMARY KEY (sessao_id, chave_hash)
);
-- Ativa RLS também para os resultados temporários do chat.
ALTER TABLE chat_operacoes ENABLE ROW LEVEL SECURITY;
-- Retira o acesso concedido ao papel público.
REVOKE ALL ON TABLE chat_operacoes FROM PUBLIC;
-- Revoga os privilégios dos papéis de acesso à Data API, quando existentes.
DO $$ DECLARE papel TEXT; BEGIN
 FOREACH papel IN ARRAY ARRAY['anon','authenticated'] LOOP
  IF to_regrole(papel) IS NOT NULL THEN EXECUTE format('REVOKE ALL ON TABLE chat_operacoes FROM %I',papel); END IF;
 END LOOP;
END $$;
