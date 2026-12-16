-- Restore historical product links required by request creation and details.
-- Apply with search_path set to public in Neon. This migration is safe to re-run.
CREATE TABLE IF NOT EXISTS solicitacao_produtos (
    solicitacao_id BIGINT NOT NULL REFERENCES solicitacoes(id) ON DELETE CASCADE,
    produto_id BIGINT NOT NULL REFERENCES produtos(id) ON DELETE RESTRICT,
    ordem INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (solicitacao_id, produto_id)
);

CREATE INDEX IF NOT EXISTS idx_solicitacao_produtos_produto
    ON solicitacao_produtos(produto_id);

-- Rebuild associations from report references when present.
INSERT INTO solicitacao_produtos (solicitacao_id, produto_id, ordem)
SELECT r.solicitacao_id, p.id, (it.ordem - 1)::INTEGER
FROM relatorios r
CROSS JOIN LATERAL jsonb_array_elements_text(
    CASE
        WHEN jsonb_typeof(r.dados_triagem->'produto_slugs') = 'array'
            THEN r.dados_triagem->'produto_slugs'
        ELSE '[]'::JSONB
    END
) WITH ORDINALITY AS it(slug, ordem)
JOIN produtos p ON p.slug = it.slug
ON CONFLICT (solicitacao_id, produto_id) DO NOTHING;

-- Older reports stored only the first product slug.
INSERT INTO solicitacao_produtos (solicitacao_id, produto_id, ordem)
SELECT r.solicitacao_id, p.id, 0
FROM relatorios r
JOIN produtos p ON p.slug = r.dados_triagem->>'produto_slug'
WHERE r.dados_triagem->>'produto_slug' IS NOT NULL
ON CONFLICT (solicitacao_id, produto_id) DO NOTHING;

ALTER TABLE solicitacao_produtos ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE solicitacao_produtos FROM PUBLIC;

DO $$
DECLARE papel TEXT;
BEGIN
    FOREACH papel IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF to_regrole(papel) IS NOT NULL THEN
            EXECUTE format('REVOKE ALL ON TABLE solicitacao_produtos FROM %I', papel);
        END IF;
    END LOOP;
END
$$;
