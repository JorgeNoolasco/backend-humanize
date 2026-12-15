-- Amplia o campo para comportar a formatação aceita pela API.
ALTER TABLE solicitacoes ALTER COLUMN telefone TYPE VARCHAR(24);
-- Vínculos relacionais preservam o interesse histórico mesmo se o produto for ocultado.
CREATE TABLE IF NOT EXISTS solicitacao_produtos (
    -- Chave estrangeira da solicitação; a exclusão dela remove o vínculo.
    solicitacao_id BIGINT NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
    -- Chave estrangeira para o produto; RESTRICT preserva referências históricas.
    produto_id BIGINT NOT NULL REFERENCES produtos(id) ON DELETE RESTRICT,
    -- Posição de apresentação do produto na solicitação.
    ordem INTEGER NOT NULL DEFAULT 0,
    -- A chave composta impede vincular o mesmo produto duas vezes.
    PRIMARY KEY (solicitacao_id, produto_id)
);
-- Acelera consultas aos vínculos a partir do produto.
CREATE INDEX IF NOT EXISTS idx_solicitacao_produtos_produto ON solicitacao_produtos(produto_id);
-- Recupera apenas referências existentes do formato anterior; não cria produtos.
INSERT INTO solicitacao_produtos (solicitacao_id, produto_id)
SELECT r.solicitacao_id, p.id
FROM relatorios r JOIN produtos p ON p.slug = r.dados_triagem->>'produto_slug'
WHERE r.dados_triagem->>'produto_slug' IS NOT NULL
ON CONFLICT (solicitacao_id, produto_id) DO NOTHING;
