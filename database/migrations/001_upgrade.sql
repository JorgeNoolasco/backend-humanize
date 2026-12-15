-- Migração aditiva: preserva registros e histórico legados.
-- Identificador textual estável e único da categoria.
ALTER TABLE categorias ADD COLUMN IF NOT EXISTS slug TEXT;
-- Texto opcional exibido como selo da categoria.
ALTER TABLE categorias ADD COLUMN IF NOT EXISTS selo TEXT;
-- Ordem de apresentação da categoria.
ALTER TABLE categorias ADD COLUMN IF NOT EXISTS ordem INTEGER NOT NULL DEFAULT 0;
-- Identificador textual estável e único da aplicação.
ALTER TABLE aplicacoes ADD COLUMN IF NOT EXISTS slug TEXT;
-- Identificador textual estável e único do produto.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS slug TEXT;
-- Imagens do produto em estrutura JSONB, inicialmente uma lista vazia.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS fotos JSONB NOT NULL DEFAULT '[]'::jsonb;
-- Referência opcional à imagem de medidas.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS imagem_medidas TEXT;
-- Resumo opcional usado na apresentação do produto.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS resumo_card TEXT;
-- Volume no formato JSON informado pelo catálogo.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS volume_l JSONB;
-- Capacidade no formato JSON informado pelo catálogo.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS capacidade JSONB;
-- Medidas no formato JSON informado pelo catálogo.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS medidas JSONB;
-- Tamanhos disponíveis no formato JSON informado pelo catálogo.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS tamanhos JSONB;
-- Opções disponíveis no formato JSON informado pelo catálogo.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS opcoes JSONB;
-- Ordem de apresentação do produto.
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS ordem INTEGER NOT NULL DEFAULT 0;
-- Preenche slugs legados ainda ausentes sem excluir registros existentes.
UPDATE categorias SET slug='categoria-'||id WHERE slug IS NULL;
UPDATE aplicacoes SET slug='aplicacao-'||id WHERE slug IS NULL;
UPDATE produtos SET slug='produto-'||id WHERE slug IS NULL;
-- O índice único impede slugs duplicados para esta entidade.
CREATE UNIQUE INDEX IF NOT EXISTS categorias_slug_unique ON categorias(slug);
-- O índice único impede slugs duplicados para esta entidade.
CREATE UNIQUE INDEX IF NOT EXISTS aplicacoes_slug_unique ON aplicacoes(slug);
-- O índice único impede slugs duplicados para esta entidade.
CREATE UNIQUE INDEX IF NOT EXISTS produtos_slug_unique ON produtos(slug);
-- Depois do preenchimento, os slugs passam a ser obrigatórios.
ALTER TABLE categorias ALTER COLUMN slug SET NOT NULL;
ALTER TABLE aplicacoes ALTER COLUMN slug SET NOT NULL;
ALTER TABLE produtos ALTER COLUMN slug SET NOT NULL;
-- Decisão administrativa humana, independente da sugestão da IA.
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS sob_medida BOOLEAN;
-- Chave estrangeira opcional para o usuário responsável.
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS responsavel_id BIGINT REFERENCES usuarios(id);
-- Instante em que o consentimento foi registrado.
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS consentimento_em TIMESTAMPTZ;
-- Versão do aviso apresentada no consentimento.
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS aviso_privacidade_versao TEXT;
-- Chave única usada para reconhecer reenvios da mesma solicitação.
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS idempotency_key TEXT UNIQUE;
-- Resumo dos dados recebidos para detectar reutilização indevida da chave.
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS idempotency_digest TEXT;
CREATE TABLE IF NOT EXISTS sessoes_chat (
 -- UUID primário, hash da credencial e etapa atual do atendimento.
 id UUID PRIMARY KEY, token_hash TEXT NOT NULL, etapa TEXT NOT NULL,
 -- Contador persistente e contexto temporário em JSONB.
 mensagens_count INTEGER NOT NULL DEFAULT 0, contexto JSONB NOT NULL DEFAULT '[]'::jsonb,
 -- Triagem e contato temporários em JSONB, além do instante do consentimento.
 triagem JSONB, dados_contato JSONB, consentimento_em TIMESTAMPTZ,
 -- Versão do aviso, prazo de expiração e data de criação.
 aviso_versao TEXT, expira_em TIMESTAMPTZ NOT NULL, criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Acelera a busca de sessões vencidas pela rotina de limpeza.
CREATE INDEX IF NOT EXISTS idx_sessoes_expira ON sessoes_chat(expira_em);
CREATE TABLE IF NOT EXISTS rate_limits (
 -- Hash da chave de limite, janela temporal e quantidade registrada.
 chave TEXT NOT NULL, janela TIMESTAMPTZ NOT NULL, total INTEGER NOT NULL DEFAULT 0,
 -- A chave composta garante um contador por origem lógica e janela.
 PRIMARY KEY(chave,janela)
);
