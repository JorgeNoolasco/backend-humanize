-- Insere aplicações e produtos fictícios para demonstração; não é catálogo real.
INSERT INTO aplicacoes(nome,slug,descricao) VALUES
('Ventilação e acabamento','ventilacao_acabamento','Aplicação do catálogo'),
('Drenagem','drenagem','Aplicação do catálogo'),
('Esgoto','esgoto','Aplicação do catálogo'),
('Instalações elétricas','eletrica','Aplicação do catálogo')
ON CONFLICT (slug) DO NOTHING;
INSERT INTO categorias(nome,descricao) VALUES ('Demonstração','DADOS DE DEMONSTRAÇÃO: categoria fictícia')
ON CONFLICT (nome) DO NOTHING;
INSERT INTO produtos(categoria_id,nome,descricao,medidas,caracteristicas)
SELECT c.id, d.nome, 'DADOS DE DEMONSTRAÇÃO: produto fictício, não representa o catálogo real.', 'Não informado', '[]'::jsonb
FROM categorias c CROSS JOIN (VALUES ('[DEMO] Produto A'),('[DEMO] Produto B'),('[DEMO] Produto C')) d(nome)
WHERE c.nome='Demonstração' AND NOT EXISTS (SELECT 1 FROM produtos p WHERE p.nome=d.nome);
-- Vincula os produtos de demonstração às aplicações correspondentes.
INSERT INTO produto_aplicacoes(produto_id,aplicacao_id)
SELECT p.id,a.id FROM produtos p JOIN aplicacoes a ON (p.nome,a.slug) IN
(('[DEMO] Produto A','drenagem'),('[DEMO] Produto B','esgoto'),('[DEMO] Produto C','eletrica'))
ON CONFLICT DO NOTHING;
