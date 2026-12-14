-- Funcionários e administradores autenticados; a senha é armazenada como hash.
CREATE TABLE IF NOT EXISTS usuarios (
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(120) NOT NULL, email VARCHAR(255) NOT NULL,
 senha_hash TEXT NOT NULL, perfil VARCHAR(20) NOT NULL CHECK (perfil IN ('admin','funcionario')),
 ativo BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS usuarios_email_lower ON usuarios(lower(email));
-- Aplicações e categorias classificam o catálogo apresentado na triagem.
CREATE TABLE IF NOT EXISTS aplicacoes (
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(120) UNIQUE NOT NULL, slug VARCHAR(60) UNIQUE NOT NULL,
 descricao TEXT, ativo BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS categorias (
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(100) UNIQUE NOT NULL, descricao TEXT, ativo BOOLEAN NOT NULL DEFAULT TRUE
);
-- Produtos pertencem a uma categoria e podem ter características estruturadas.
CREATE TABLE IF NOT EXISTS produtos (
 id BIGSERIAL PRIMARY KEY, categoria_id BIGINT NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
 nome VARCHAR(150) NOT NULL, descricao TEXT, medidas TEXT, imagem TEXT,
 caracteristicas JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(caracteristicas)='array'),
 ativo BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Associação muitos-para-muitos entre produtos e suas aplicações.
CREATE TABLE IF NOT EXISTS produto_aplicacoes (
 produto_id BIGINT REFERENCES produtos(id) ON DELETE CASCADE,
 aplicacao_id BIGINT REFERENCES aplicacoes(id) ON DELETE CASCADE, PRIMARY KEY(produto_id,aplicacao_id)
);
-- A solicitação registra contato, consentimento e estado do atendimento humano.
CREATE TABLE IF NOT EXISTS solicitacoes (
 id BIGSERIAL PRIMARY KEY, usuario_responsavel BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
 nome_cliente VARCHAR(100) NOT NULL, telefone VARCHAR(11) NOT NULL CHECK (telefone ~ '^[0-9]{10,11}$'),
 tipo_solicitacao VARCHAR(30) NOT NULL CHECK (tipo_solicitacao IN ('ventilacao_acabamento','drenagem','esgoto','eletrica','outro')),
 status VARCHAR(25) NOT NULL DEFAULT 'nova' CHECK (status IN ('nova','em_atendimento','aguardando_cliente','concluida','cancelada')),
 aceite_lgpd BOOLEAN NOT NULL CHECK (aceite_lgpd), aceite_lgpd_em TIMESTAMPTZ NOT NULL,
 criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Relaciona produtos de interesse à solicitação sem duplicar o catálogo.
CREATE TABLE IF NOT EXISTS solicitacao_produto (
 solicitacao_id BIGINT REFERENCES solicitacoes(id) ON DELETE CASCADE,
 produto_id BIGINT REFERENCES produtos(id) ON DELETE RESTRICT, PRIMARY KEY(solicitacao_id,produto_id)
);
-- Guarda o resumo estruturado da triagem vinculado a uma única solicitação.
CREATE TABLE IF NOT EXISTS relatorios (
 id BIGSERIAL PRIMARY KEY, solicitacao_id BIGINT UNIQUE NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
 resumo TEXT, finalidade TEXT, medidas_informadas JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(medidas_informadas)='object'),
 local_instalacao TEXT, informacoes_pendentes JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(informacoes_pendentes)='array'),
 sob_medida BOOLEAN, validacao_tecnica_necessaria BOOLEAN NOT NULL DEFAULT TRUE,
 encaminhar_atendente BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- A sessão é temporária; contexto é apagado ao encerrar ou expirar.
CREATE TABLE IF NOT EXISTS chat_sessoes (
 id UUID PRIMARY KEY, token_hash CHAR(64) NOT NULL,
 estado TEXT NOT NULL CHECK (estado IN ('iniciada','em_triagem','aguardando_dados','encaminhada','finalizada','expirada')),
 contexto JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(contexto)='object'),
 mensagens_cliente SMALLINT NOT NULL DEFAULT 0 CHECK (mensagens_cliente BETWEEN 0 AND 8),
 ip_hash CHAR(64) NOT NULL, solicitacao_id BIGINT REFERENCES solicitacoes(id) ON DELETE SET NULL,
 criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(), expira_em TIMESTAMPTZ NOT NULL
);
-- Índices apoiam limpeza de sessões, filtros do catálogo e consultas do painel.
CREATE INDEX IF NOT EXISTS idx_chat_sessoes_expira ON chat_sessoes(expira_em);
CREATE INDEX IF NOT EXISTS idx_chat_sessoes_ip_estado ON chat_sessoes(ip_hash,estado);
CREATE INDEX IF NOT EXISTS idx_produtos_categoria ON produtos(categoria_id);
CREATE INDEX IF NOT EXISTS idx_produtos_ativo ON produtos(ativo);
CREATE INDEX IF NOT EXISTS idx_produto_aplicacoes_aplicacao ON produto_aplicacoes(aplicacao_id);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_status_data ON solicitacoes(status,criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_responsavel ON solicitacoes(usuario_responsavel);
CREATE INDEX IF NOT EXISTS idx_relatorios_sob_medida ON relatorios(sob_medida) WHERE sob_medida;
