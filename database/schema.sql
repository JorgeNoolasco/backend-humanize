-- PostgreSQL: 8 tabelas principais do MVP.
-- Usuários internos: senha_hash guarda somente o hash e perfil limita o papel cadastrado.
CREATE TABLE IF NOT EXISTS usuarios (
 -- Identificador primário, nome exibido e e-mail único de autenticação.
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(120) NOT NULL, email VARCHAR(255) UNIQUE NOT NULL,
 -- Hash de senha e perfil restrito aos papéis internos aceitos.
 senha_hash TEXT NOT NULL, perfil VARCHAR(20) NOT NULL CHECK(perfil IN ('admin','funcionario')),
 -- Indicador de acesso ativo e instante de criação com fuso horário.
 ativo BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Aplicações agrupam os usos que podem ser associados aos produtos.
CREATE TABLE IF NOT EXISTS aplicacoes (
 -- Identificador primário, nome único, descrição e visibilidade da aplicação.
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(120) UNIQUE NOT NULL, descricao TEXT, ativo BOOLEAN DEFAULT TRUE
);
-- Categorias organizam os produtos do catálogo.
CREATE TABLE IF NOT EXISTS categorias (
 -- Identificador primário, nome único, descrição e visibilidade da categoria.
 id BIGSERIAL PRIMARY KEY, nome VARCHAR(100) UNIQUE NOT NULL, descricao TEXT, ativo BOOLEAN DEFAULT TRUE
);
-- Ao excluir uma categoria, a referência dos produtos passa a NULL (SET NULL).
-- Especificações são guardadas em JSONB; esta versão usa um objeto como padrão.
CREATE TABLE IF NOT EXISTS produtos (
 -- Identificador primário e chave estrangeira opcional para a categoria.
 id BIGSERIAL PRIMARY KEY, categoria_id BIGINT REFERENCES categorias(id) ON DELETE SET NULL,
 -- Nome, descrição, imagem e especificações técnicas em JSONB.
 nome VARCHAR(150) NOT NULL, descricao TEXT, imagem_url TEXT, especificacoes JSONB NOT NULL DEFAULT '{}'::jsonb,
 -- Visibilidade e datas de criação e atualização com fuso horário.
 ativo BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ DEFAULT NOW(), atualizado_em TIMESTAMPTZ DEFAULT NOW()
);
-- Tabela intermediária: um produto pode ter várias aplicações e vice-versa.
-- A chave composta impede repetir a mesma associação; CASCADE remove vínculos órfãos.
CREATE TABLE IF NOT EXISTS produto_aplicacoes (
 -- Chave estrangeira para o produto; CASCADE remove seus vínculos ao excluí-lo.
 produto_id BIGINT REFERENCES produtos(id) ON DELETE CASCADE,
 -- Chave estrangeira para aplicação e chave primária composta que evita duplicatas.
 aplicacao_id BIGINT REFERENCES aplicacoes(id) ON DELETE CASCADE, PRIMARY KEY(produto_id,aplicacao_id)
);
-- Registra contato, mensagem inicial, status e o indicador de consentimento.
-- CHECK restringe os valores aceitos para o status do atendimento.
CREATE TABLE IF NOT EXISTS solicitacoes (
 -- Identificador primário e dados essenciais de contato do cliente.
 id BIGSERIAL PRIMARY KEY, nome_cliente VARCHAR(120) NOT NULL, telefone VARCHAR(20) NOT NULL,
 -- E-mail opcional e mensagem inicial registrada para o atendimento.
 email VARCHAR(255), mensagem_inicial TEXT NOT NULL,
 -- Estado administrativo limitado aos cinco valores aceitos pelo CHECK.
 status VARCHAR(25) NOT NULL DEFAULT 'nova' CHECK(status IN ('nova','em_atendimento','aguardando_cliente','concluida','cancelada')),
 -- Consentimento registrado e datas de criação e atualização com fuso horário.
 consentimento_dados BOOLEAN NOT NULL DEFAULT FALSE, criado_em TIMESTAMPTZ DEFAULT NOW(), atualizado_em TIMESTAMPTZ DEFAULT NOW()
);
-- Nesta versão, as mensagens são persistidas e vinculadas a uma solicitação.
-- A exclusão da solicitação também apaga suas mensagens pelo CASCADE.
CREATE TABLE IF NOT EXISTS mensagens (
 -- Identificador primário e referência à solicitação, removida em cascata.
 id BIGSERIAL PRIMARY KEY, solicitacao_id BIGINT NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
 -- Tipo de remetente restringido pelo CHECK; registros históricos são preservados.
 remetente VARCHAR(20) NOT NULL CHECK(remetente IN ('cliente','ia','funcionario')),
 -- Conteúdo da nota e momento de criação; o fluxo atual não salva histórico do chat.
 conteudo TEXT NOT NULL, criado_em TIMESTAMPTZ DEFAULT NOW()
);
-- UNIQUE em solicitacao_id permite no máximo um relatório para cada solicitação.
-- Os dados estruturados da triagem ficam na coluna JSONB dados_triagem.
CREATE TABLE IF NOT EXISTS relatorios (
 -- Identificador primário e referência única à solicitação correspondente.
 id BIGSERIAL PRIMARY KEY, solicitacao_id BIGINT UNIQUE NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
 -- Resumo textual e objeto JSONB com os dados estruturados da triagem.
 resumo TEXT NOT NULL, dados_triagem JSONB NOT NULL DEFAULT '{}'::jsonb,
 -- Indicação de encaminhamento e instante de criação com fuso horário.
 encaminhar_funcionario BOOLEAN NOT NULL DEFAULT TRUE, criado_em TIMESTAMPTZ DEFAULT NOW()
);
-- Índices auxiliam as buscas por categoria e por status/data de criação.
CREATE INDEX IF NOT EXISTS idx_produtos_categoria ON produtos(categoria_id);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_status_data ON solicitacoes(status,criado_em DESC);
