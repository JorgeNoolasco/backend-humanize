-- Dados fictícios exclusivos para ambiente de desenvolvimento/teste.
-- Nunca execute no banco de produção.
-- Inclui uma aplicação fictícia apenas quando seu slug ainda não existir.
INSERT INTO aplicacoes(slug,nome,descricao) VALUES ('demonstracao','Demonstração','Dados fictícios') ON CONFLICT(slug) DO NOTHING;
-- Inclui uma categoria fictícia apenas quando seu slug ainda não existir.
INSERT INTO categorias(slug,nome,descricao) VALUES ('demonstracao','Demonstração','Dados fictícios') ON CONFLICT(slug) DO NOTHING;
-- Associa o produto fictício à categoria de demonstração existente.
INSERT INTO produtos(slug,categoria_id,nome,descricao,especificacoes)
 SELECT 'produto-demonstracao',id,'Produto demonstrativo','Produto fictício, não representa o catálogo real.', '{"demonstracao":true}'::jsonb
 FROM categorias WHERE slug='demonstracao' ON CONFLICT(slug) DO NOTHING;
