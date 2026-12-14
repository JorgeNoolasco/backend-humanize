-- SOMENTE DESENVOLVIMENTO: operação destrutiva, exclui histórico e dados legados.
-- Não aplicar a dados reais. Faça backup e planeje migração auditada em produção.
BEGIN;
DROP TABLE IF EXISTS mensagens CASCADE;
DROP TABLE IF EXISTS relatorios CASCADE;
DROP TABLE IF EXISTS solicitacoes CASCADE;
ALTER TABLE usuarios DROP CONSTRAINT IF EXISTS usuarios_email_key;
CREATE UNIQUE INDEX IF NOT EXISTS usuarios_email_lower ON usuarios(lower(email));
ALTER TABLE aplicacoes ADD COLUMN slug VARCHAR(60);
UPDATE aplicacoes SET slug = CASE nome WHEN 'Drenagem' THEN 'drenagem' WHEN 'Esgoto' THEN 'esgoto' WHEN 'Ventilação e acabamento' THEN 'ventilacao_acabamento' WHEN 'Instalações elétricas' THEN 'eletrica' ELSE 'legado_' || id END;
ALTER TABLE aplicacoes ALTER COLUMN slug SET NOT NULL;
ALTER TABLE aplicacoes ADD UNIQUE (slug);
ALTER TABLE produtos RENAME COLUMN imagem_url TO imagem;
ALTER TABLE produtos DROP COLUMN especificacoes;
ALTER TABLE produtos ADD COLUMN medidas TEXT;
ALTER TABLE produtos ADD COLUMN caracteristicas JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(caracteristicas)='array');
INSERT INTO categorias(nome,descricao) VALUES ('Legado sem categoria','Categoria criada durante a migração') ON CONFLICT (nome) DO NOTHING;
UPDATE produtos SET categoria_id=(SELECT id FROM categorias WHERE nome='Legado sem categoria') WHERE categoria_id IS NULL;
ALTER TABLE produtos DROP CONSTRAINT produtos_categoria_id_fkey;
ALTER TABLE produtos ALTER COLUMN categoria_id SET NOT NULL;
ALTER TABLE produtos ADD FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE RESTRICT;
CREATE TABLE solicitacoes (
 id BIGSERIAL PRIMARY KEY, usuario_responsavel BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
 nome_cliente VARCHAR(100) NOT NULL, telefone VARCHAR(11) NOT NULL CHECK (telefone ~ '^[0-9]{10,11}$'),
 tipo_solicitacao VARCHAR(30) NOT NULL CHECK (tipo_solicitacao IN ('ventilacao_acabamento','drenagem','esgoto','eletrica','outro')),
 status VARCHAR(25) NOT NULL DEFAULT 'nova' CHECK (status IN ('nova','em_atendimento','aguardando_cliente','concluida','cancelada')),
 aceite_lgpd BOOLEAN NOT NULL CHECK (aceite_lgpd), aceite_lgpd_em TIMESTAMPTZ NOT NULL,
 criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE solicitacao_produto (solicitacao_id BIGINT REFERENCES solicitacoes(id) ON DELETE CASCADE, produto_id BIGINT REFERENCES produtos(id) ON DELETE RESTRICT, PRIMARY KEY(solicitacao_id,produto_id));
CREATE TABLE relatorios (
 id BIGSERIAL PRIMARY KEY, solicitacao_id BIGINT UNIQUE NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
 resumo TEXT NOT NULL DEFAULT 'Não informado', necessidade TEXT NOT NULL DEFAULT 'Não informado', medidas_informadas TEXT NOT NULL DEFAULT 'Não informado',
 local_instalacao TEXT NOT NULL DEFAULT 'Não informado', circulacao TEXT NOT NULL DEFAULT 'Não informado',
 informacoes_pendentes JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(informacoes_pendentes)='array'),
 sob_medida BOOLEAN NOT NULL DEFAULT FALSE, encaminhar_funcionario BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_produtos_ativo ON produtos(ativo);
CREATE INDEX IF NOT EXISTS idx_produto_aplicacoes_aplicacao ON produto_aplicacoes(aplicacao_id);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_status_data ON solicitacoes(status,criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_responsavel ON solicitacoes(usuario_responsavel);
CREATE INDEX IF NOT EXISTS idx_relatorios_sob_medida ON relatorios(sob_medida) WHERE sob_medida;
-- Sessões guardam somente contexto temporário, a remover ao terminar ou expirar.
CREATE TABLE chat_sessoes (
 id UUID PRIMARY KEY, token_hash CHAR(64) NOT NULL,
 estado TEXT NOT NULL CHECK (estado IN ('iniciada','em_triagem','aguardando_dados','encaminhada','finalizada','expirada')),
 contexto JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(contexto)='object'),
 mensagens_cliente SMALLINT NOT NULL DEFAULT 0 CHECK (mensagens_cliente BETWEEN 0 AND 8),
 ip_hash CHAR(64) NOT NULL, solicitacao_id BIGINT REFERENCES solicitacoes(id) ON DELETE SET NULL,
 criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), expira_em TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_chat_sessoes_expira ON chat_sessoes(expira_em);
CREATE INDEX idx_chat_sessoes_ip_estado ON chat_sessoes(ip_hash,estado);
COMMIT;
