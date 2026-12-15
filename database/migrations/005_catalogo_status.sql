ALTER TABLE produtos ADD COLUMN IF NOT EXISTS medida_cm TEXT;
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS peso_aprox_kg NUMERIC;

ALTER TABLE solicitacoes DROP CONSTRAINT solicitacoes_status_check;
UPDATE solicitacoes SET status = 'em_atendimento' WHERE status = 'aguardando_cliente';
ALTER TABLE solicitacoes ADD CONSTRAINT solicitacoes_status_check
    CHECK (status IN ('nova', 'em_atendimento', 'concluida', 'cancelada'));
