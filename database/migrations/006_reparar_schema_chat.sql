-- Applied as one transaction by scripts/migrar_banco.py.
-- Reconcile schema drift found in production without removing existing data.
-- These fields are queried by chat_repository._sessao and the reservation flow.
ALTER TABLE sessoes_chat
    ADD COLUMN IF NOT EXISTS processamento_id UUID;
ALTER TABLE sessoes_chat
    ADD COLUMN IF NOT EXISTS processamento_expira_em TIMESTAMPTZ;

-- solicitacoes_repository writes and reads this report-origin flag.
ALTER TABLE relatorios
    ADD COLUMN IF NOT EXISTS gerado_por_ia BOOLEAN;

-- Required for the chat idempotency queries in chat_repository.
CREATE TABLE IF NOT EXISTS chat_operacoes (
    sessao_id UUID NOT NULL REFERENCES sessoes_chat(id) ON DELETE CASCADE,
    chave_hash TEXT NOT NULL,
    mensagem_hash TEXT NOT NULL,
    processamento_id UUID NOT NULL,
    estado TEXT NOT NULL CHECK (estado IN ('processando', 'concluido')),
    resposta JSONB,
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (sessao_id, chave_hash)
);

ALTER TABLE chat_operacoes ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE chat_operacoes FROM PUBLIC;

DO $$
DECLARE papel TEXT;
BEGIN
    FOREACH papel IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF to_regrole(papel) IS NOT NULL THEN
            EXECUTE format('REVOKE ALL ON TABLE chat_operacoes FROM %I', papel);
        END IF;
    END LOOP;
END
$$;
