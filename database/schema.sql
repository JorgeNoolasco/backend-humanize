-- PostgreSQL: 8 tabelas principais do MVP.
-- Usuários internos: senha_hash guarda somente o hash e perfil limita o papel cadastrado.
CREATE TABLE IF NOT EXISTS usuarios (
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(120) NOT NULL, email VARCHAR(255) UNIQUE NOT NULL,
 senha_hash TEXT NOT NULL, perfil VARCHAR(20) NOT NULL CHECK(perfil IN ('admin','funcionario')),
 ativo BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Aplicações agrupam os usos que podem ser associados aos produtos.
CREATE TABLE IF NOT EXISTS aplicacoes (
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(120) UNIQUE NOT NULL, descricao TEXT, ativo BOOLEAN DEFAULT TRUE
);
-- Categorias organizam os produtos do catálogo.
CREATE TABLE IF NOT EXISTS categorias (
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(100) UNIQUE NOT NULL, descricao TEXT, ativo BOOLEAN DEFAULT TRUE
);
-- Ao excluir uma categoria, a referência dos produtos passa a NULL (SET NULL).
-- Especificações são guardadas em JSONB; esta versão usa um objeto como padrão.
CREATE TABLE IF NOT EXISTS produtos (
 id BIGSERIAL PRIMARY KEY, categoria_id BIGINT REFERENCES categorias(id) ON DELETE SET NULL,
 nome VARCHAR(150) NOT NULL, descricao TEXT, imagem_url TEXT, especificacoes JSONB NOT NULL DEFAULT '{}'::jsonb,
 ativo BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ DEFAULT NOW(), atualizado_em TIMESTAMPTZ DEFAULT NOW()
);
-- Tabela intermediária: um produto pode ter várias aplicações e vice-versa.
-- A chave composta impede repetir a mesma associação; CASCADE remove vínculos órfãos.
CREATE TABLE IF NOT EXISTS produto_aplicacoes (
 produto_id BIGINT REFERENCES produtos(id) ON DELETE CASCADE,
 aplicacao_id BIGINT REFERENCES aplicacoes(id) ON DELETE CASCADE, PRIMARY KEY(produto_id,aplicacao_id)
);
-- Registra contato, mensagem inicial, status e o indicador de consentimento.
-- CHECK restringe os valores aceitos para o status do atendimento.
CREATE TABLE IF NOT EXISTS solicitacoes (
 id BIGSERIAL PRIMARY KEY, nome_cliente VARCHAR(120) NOT NULL, telefone VARCHAR(20) NOT NULL,
 email VARCHAR(255), mensagem_inicial TEXT NOT NULL,
 status VARCHAR(25) NOT NULL DEFAULT 'nova' CHECK(status IN ('nova','em_atendimento','aguardando_cliente','concluida','cancelada')),
 consentimento_dados BOOLEAN NOT NULL DEFAULT FALSE, criado_em TIMESTAMPTZ DEFAULT NOW(), atualizado_em TIMESTAMPTZ DEFAULT NOW()
);
-- Nesta versão, as mensagens são persistidas e vinculadas a uma solicitação.
-- A exclusão da solicitação também apaga suas mensagens pelo CASCADE.
CREATE TABLE IF NOT EXISTS mensagens (
 id BIGSERIAL PRIMARY KEY, solicitacao_id BIGINT NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
 remetente VARCHAR(20) NOT NULL CHECK(remetente IN ('cliente','ia','funcionario')),
 conteudo TEXT NOT NULL, criado_em TIMESTAMPTZ DEFAULT NOW()
);
-- UNIQUE em solicitacao_id permite no máximo um relatório para cada solicitação.
-- Os dados estruturados da triagem ficam na coluna JSONB dados_triagem.
CREATE TABLE IF NOT EXISTS relatorios (
 id BIGSERIAL PRIMARY KEY, solicitacao_id BIGINT UNIQUE NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
 resumo TEXT NOT NULL, dados_triagem JSONB NOT NULL DEFAULT '{}'::jsonb,
 encaminhar_funcionario BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ DEFAULT NOW()
);
-- Índices auxiliam as buscas por categoria e por status/data de criação.
CREATE INDEX IF NOT EXISTS idx_produtos_categoria ON produtos(categoria_id);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_status_data ON solicitacoes(status,criado_em DESC);
