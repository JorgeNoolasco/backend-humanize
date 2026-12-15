-- Catálogo real da ECOCAIXAS para o banco do Humanize (PostgreSQL).
-- Origem: assets/dados/catalogo.json do front (3 categorias, 4 aplicações, 20 produtos).
--
-- ANTES: aplicar o schema e as migrações do back (python -m scripts.migrar_banco).
-- NÃO executar o database/seed.sql no mesmo banco: ele cria um produto fictício.
-- Pode rodar mais de uma vez sem duplicar, mas rodar de novo desfaz as edições
-- feitas no painel nestes 20 produtos (menos ocultar/reativar, que é mantido).
--
-- As imagens ficam no front: aqui vai só o caminho (assets/img/produtos/...).
-- Ficaram de fora as anotações internas e o que a empresa ainda não confirmou
-- (ex.: a descrição do meio-fio fica vazia).

BEGIN;

-- 1. Campos que as caixas sifonadas usam e o back ainda não tem (ponto 6 do relatório).
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS medida_cm TEXT;
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS peso_aprox_kg NUMERIC;

-- 2. Categorias
INSERT INTO categorias (slug, nome, selo, ordem, descricao) VALUES
  ('caixas-passagem', 'Caixas de passagem e inspeção', 'Item em destaque', 1,
   'As caixas de passagem de esgoto e água pluvial da ECOCAIXAS são fabricadas em concreto armado, no formato quadrado, com caimento no fundo da caixa para o centro, direcionando a água e rejeitos para a saída. As tampas podem ser comuns para tráfego de pedestres, reforçadas para tráfego de veículos, cega ou com grelha. Possuem pré-entradas, adaptando-se facilmente ao seu projeto.'),
  ('caixas-sifonadas', 'Caixas sifonadas gordura/sabão', 'Mais vendidos', 2,
   'A caixa sifonada tem função importante no tratamento preliminar do esgoto. Ela retém resíduos sólidos e serve para separar a gordura da água, o que evita entupimentos na rede coletora de esgoto e facilita o tratamento da água. Consequentemente, contribui com a preservação de rios e mananciais. Nossas caixas são PADRÃO COPASA e respeitam integralmente a NBR 8160.'),
  ('diversos', 'Produtos diversos', 'Novidades', 3,
   'A ECOCAIXAS se diferencia no mercado por fazer produtos sob encomenda para atender a necessidade da sua obra.')
ON CONFLICT (slug) DO UPDATE SET
  nome = EXCLUDED.nome, selo = EXCLUDED.selo, ordem = EXCLUDED.ordem, descricao = EXCLUDED.descricao;

-- 3. Aplicações
INSERT INTO aplicacoes (slug, nome) VALUES
  ('esgoto', 'Esgoto'),
  ('agua-pluvial-drenagem', 'Água pluvial e drenagem'),
  ('muros-acabamento', 'Muros e acabamento'),
  ('pavimentacao', 'Pavimentação')
ON CONFLICT (slug) DO UPDATE SET nome = EXCLUDED.nome;

-- 4. Produtos

-- ---------- Caixas de passagem e inspeção ----------

-- 1. Caixa de passagem para esgoto
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-passagem'),
  'caixa-passagem-esgoto',
  'Caixa de passagem para esgoto',  -- nome
  'Caixa de passagem com caixilho e tampa cega.',  -- descricao
  'Tamanhos: 20, 30, 40, 50, 60, 60 c/ 40h, 80 e 100 cm',  -- resumo_card
  '["assets/img/produtos/caixas-passagem/caixa-passagem-esgoto-1.jpg", "assets/img/produtos/caixas-passagem/caixa-passagem-esgoto-2.jpg"]'::jsonb,  -- fotos
  NULL,  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  NULL,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  '[{"nome": "Caixa de 20", "medida_interna_cm": "20×20×17", "medida_externa_cm": "24×24×20", "peso_aprox_kg": 14, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-20.jpg"}, {"nome": "Caixa de 30", "medida_interna_cm": "30×30×17", "medida_externa_cm": "36×36×20", "peso_aprox_kg": 46, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-30.jpg"}, {"nome": "Caixa de 40", "medida_interna_cm": "40×40×17", "medida_externa_cm": "46×46×20", "peso_aprox_kg": 65, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-40.jpg"}, {"nome": "Caixa de 50", "medida_interna_cm": "50×50×17", "medida_externa_cm": "56×56×20", "peso_aprox_kg": 87, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-50.jpg"}, {"nome": "Caixa de 60", "medida_interna_cm": "60×60×17", "medida_externa_cm": "66×66×20", "peso_aprox_kg": 110, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-60.jpg"}, {"nome": "Caixa de 60 c/ 40h", "medida_interna_cm": "60×60×37", "medida_externa_cm": "66×66×40", "peso_aprox_kg": 148, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-60-40h.jpg"}, {"nome": "Caixa de 80", "medida_interna_cm": "80×80×17", "medida_externa_cm": "87×87×20", "peso_aprox_kg": 200, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-80.jpg"}, {"nome": "Caixa de 100", "medida_interna_cm": "100×100×37", "medida_externa_cm": "110×110×40", "peso_aprox_kg": 332, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-100.jpg"}]'::jsonb,  -- tamanhos
  '{"tampa": ["Tampa cega para tráfego de veículos leves", "Tampa cega para tráfego de pedestres"]}'::jsonb,  -- opcoes
  1  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 2. Caixa de passagem para água pluvial
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-passagem'),
  'caixa-passagem-pluvial',
  'Caixa de passagem para água pluvial',  -- nome
  'Caixa de passagem com caixilho e tampa com grelha de concreto ou com rebaixo para ralo.',  -- descricao
  'Tamanhos: 20, 30, 40, 50, 60, 60 c/ 40h, 80 e 100 cm',  -- resumo_card
  '["assets/img/produtos/caixas-passagem/caixa-passagem-pluvial-1.jpg", "assets/img/produtos/caixas-passagem/caixa-passagem-pluvial-2.jpg", "assets/img/produtos/caixas-passagem/caixa-passagem-pluvial-3.jpg"]'::jsonb,  -- fotos
  NULL,  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  NULL,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  '[{"nome": "Caixa de 20", "medida_interna_cm": "20×20×17", "medida_externa_cm": "24×24×20", "peso_aprox_kg": 14, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-20.jpg"}, {"nome": "Caixa de 30", "medida_interna_cm": "30×30×17", "medida_externa_cm": "36×36×20", "peso_aprox_kg": 46, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-30.jpg"}, {"nome": "Caixa de 40", "medida_interna_cm": "40×40×17", "medida_externa_cm": "46×46×20", "peso_aprox_kg": 65, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-40.jpg"}, {"nome": "Caixa de 50", "medida_interna_cm": "50×50×17", "medida_externa_cm": "56×56×20", "peso_aprox_kg": 87, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-50.jpg"}, {"nome": "Caixa de 60", "medida_interna_cm": "60×60×17", "medida_externa_cm": "66×66×20", "peso_aprox_kg": 110, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-60.jpg"}, {"nome": "Caixa de 60 c/ 40h", "medida_interna_cm": "60×60×37", "medida_externa_cm": "66×66×40", "peso_aprox_kg": 148, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-60-40h.jpg"}, {"nome": "Caixa de 80", "medida_interna_cm": "80×80×17", "medida_externa_cm": "87×87×20", "peso_aprox_kg": 200, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-80.jpg"}, {"nome": "Caixa de 100", "medida_interna_cm": "100×100×37", "medida_externa_cm": "110×110×40", "peso_aprox_kg": 332, "imagem_medidas": "assets/img/produtos/caixas-passagem/medidas/caixa-passagem-100.jpg"}]'::jsonb,  -- tamanhos
  '{"tampa": ["Tampa com grelha de concreto para tráfego de pedestres", "Tampa com rebaixo para encaixe de ralo de 20×20, para tráfego de veículos leves"]}'::jsonb,  -- opcoes
  2  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 3. Caixa de passagem com prolongador
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-passagem'),
  'caixa-passagem-montagem',
  'Caixa de passagem com prolongador',  -- nome
  'Montagem da caixa de passagem com prolongador, caixilho e tampa.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-passagem/caixa-passagem-montagem.jpg"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-passagem/medidas/caixa-passagem-montagem.jpg',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  '"Módulos de 20 cm de altura"'::jsonb,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  3  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 4. Prolongador para caixa de passagem
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-passagem'),
  'prolongador-caixa-passagem',
  'Prolongador para caixa de passagem',  -- nome
  'Sua função é prolongar a profundidade da caixa. Possui pré-entradas, caso precise conectar um cano em altura diferente.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-passagem/prolongador-caixa-passagem.jpg"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-passagem/medidas/prolongador-caixa-passagem.jpg',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  '"20 cm de altura, fabricado para todos os modelos"'::jsonb,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  4  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 5. Fundo de caixa
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-passagem'),
  'fundo-caixa',
  'Fundo de caixa',  -- nome
  'Seu fundo possui inclinação para o centro, facilitando a saída da água/esgoto e ajudando a não acumular rejeitos.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-passagem/fundo-caixa.jpg"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-passagem/medidas/fundo-caixa.jpg',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  NULL,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  5  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- ---------- Caixas sifonadas gordura/sabão ----------

-- 6. Caixa sifonada 31 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-31',
  'Caixa sifonada 31 litros',  -- nome
  'Até 2 pias/tanques.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-31.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-31.png',  -- imagem_medidas
  '31'::jsonb,  -- volume_l
  '"Até 2 pias/tanques"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '20×50×53',  -- medida_cm
  85,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  6  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 7. Caixa sifonada 63 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-63',
  'Caixa sifonada 63 litros',  -- nome
  'Até 6 pias/tanques.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-63.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-63.png',  -- imagem_medidas
  '63'::jsonb,  -- volume_l
  '"Até 6 pias/tanques"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '34×62×62',  -- medida_cm
  140,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  7  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 8. Caixa sifonada 90 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-90',
  'Caixa sifonada 90 litros',  -- nome
  'Até 10 pias/tanques.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-90.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-90.png',  -- imagem_medidas
  '90'::jsonb,  -- volume_l
  '"Até 10 pias/tanques"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '34×68×67',  -- medida_cm
  163,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  8  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 9. Caixa sifonada 124 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-124',
  'Caixa sifonada 124 litros',  -- nome
  'Até 15 pias/tanques.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-124.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-124.png',  -- imagem_medidas
  '124'::jsonb,  -- volume_l
  '"Até 15 pias/tanques"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '42×81×71',  -- medida_cm
  214,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  9  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 10. Caixa sifonada 216 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-216',
  'Caixa sifonada 216 litros',  -- nome
  'De 16 a 28 cozinhas ou até 100 refeições diárias. Menor caixa para restaurante.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-216.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-216.png',  -- imagem_medidas
  '216'::jsonb,  -- volume_l
  '"De 16 a 28 cozinhas ou até 100 refeições diárias"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '49×99×81',  -- medida_cm
  324,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  10  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 11. Caixa sifonada 288 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-288',
  'Caixa sifonada 288 litros',  -- nome
  'De 29 a 36 cozinhas ou até 125 refeições diárias.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-288.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-288.png',  -- imagem_medidas
  '288'::jsonb,  -- volume_l
  '"De 29 a 36 cozinhas ou até 125 refeições diárias"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '49×99×101',  -- medida_cm
  381,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  11  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 12. Caixa sifonada 360 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-360',
  'Caixa sifonada 360 litros',  -- nome
  'De 37 a 43 cozinhas ou até 150 refeições diárias.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-360.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-360.png',  -- imagem_medidas
  '360'::jsonb,  -- volume_l
  '"De 37 a 43 cozinhas ou até 150 refeições diárias"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '49×99×121',  -- medida_cm
  438,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  12  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 13. Caixa sifonada 432 litros
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'caixa-sifonada-432',
  'Caixa sifonada 432 litros',  -- nome
  'De 44 a 57 cozinhas ou até 200 refeições diárias.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/caixa-sifonada-432.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/caixa-sifonada-432.png',  -- imagem_medidas
  '432'::jsonb,  -- volume_l
  '"De 44 a 57 cozinhas ou até 200 refeições diárias"'::jsonb,  -- capacidade
  NULL,  -- medidas
  '49×99×141',  -- medida_cm
  495,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  13  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 14. Prolongador para caixa sifonada
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'caixas-sifonadas'),
  'prolongador-caixa-sifonada',
  'Prolongador para caixa sifonada',  -- nome
  'Tem como função prolongar a tampa de inspeção para dar a devida manutenção na caixa, sem alterar as normas técnicas e a funcionalidade da caixa.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/caixas-sifonadas/prolongador-caixa-sifonada.png"]'::jsonb,  -- fotos
  'assets/img/produtos/caixas-sifonadas/medidas/prolongador-caixa-sifonada.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  '"20 cm de altura"'::jsonb,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  14  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- ---------- Produtos diversos ----------

-- 15. Chapéu de muro / pingadeira
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'diversos'),
  'chapeu-muro',
  'Chapéu de muro / pingadeira',  -- nome
  'Chapéu de muro de 2 águas. Todos os chapéus de muro possuem friso de pingadeira no verso.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/diversos/chapeu-muro.png"]'::jsonb,  -- fotos
  'assets/img/produtos/diversos/medidas/chapeu-muro.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  NULL,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  '[{"nome": "15×80 cm"}, {"nome": "19×80 cm"}, {"nome": "23×80 cm"}, {"nome": "25×80 cm"}, {"nome": "32×80 cm"}]'::jsonb,  -- tamanhos
  NULL,  -- opcoes
  15  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 16. Canaleta em U
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'diversos'),
  'canaleta-u',
  'Canaleta em U',  -- nome
  'Canaleta de concreto para condução de água. Grelha opcional.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/diversos/canaleta-u.png"]'::jsonb,  -- fotos
  'assets/img/produtos/diversos/medidas/canaleta-u-35.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  NULL,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  '[{"nome": "35×100×25 cm (L×C×A)", "grelha_opcional": "Tradicional"}, {"nome": "20×100×16 cm (L×C×A)", "grelha_opcional": "Tradicional ou anti-folhas"}]'::jsonb,  -- tamanhos
  NULL,  -- opcoes
  16  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 17. Grelha para canaleta
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'diversos'),
  'grelha-canaleta',
  'Grelha para canaleta',  -- nome
  'Design tradicional ou modelo anti-folhas (furos redondos).',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/diversos/grelha-canaleta.png"]'::jsonb,  -- fotos
  'assets/img/produtos/diversos/medidas/canaleta-u-20-grelhas.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  NULL,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  '{"modelo": ["Tradicional (canaletas de 35 e de 20)", "Anti-folhas, furos redondos (canaleta de 20)"]}'::jsonb,  -- opcoes
  17  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 18. Bloco veneziana
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'diversos'),
  'bloco-veneziana',
  'Bloco veneziana',  -- nome
  'Permite entrada de luz e troca de ventilação enquanto protege da chuva.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/diversos/bloco-veneziana.png"]'::jsonb,  -- fotos
  'assets/img/produtos/diversos/medidas/bloco-veneziana.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  '"39×14×19 cm"'::jsonb,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  18  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 19. Cavalete T
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'diversos'),
  'cavalete-t',
  'Cavalete T',  -- nome
  'Utilizado para instalação do padrão da COPASA.',  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/diversos/cavalete-t.png"]'::jsonb,  -- fotos
  'assets/img/produtos/diversos/medidas/cavalete-t.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  '"45 cm de largura × 40 cm de altura (desenho)"'::jsonb,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  19  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 20. Meio-fio
INSERT INTO produtos (categoria_id, slug, nome, descricao, resumo_card, fotos, imagem_medidas, volume_l, capacidade, medidas, medida_cm, peso_aprox_kg, tamanhos, opcoes, ordem)
VALUES (
  (SELECT id FROM categorias WHERE slug = 'diversos'),
  'meio-fio',
  'Meio-fio',  -- nome
  NULL,  -- descricao
  NULL,  -- resumo_card
  '["assets/img/produtos/diversos/meio-fio.png"]'::jsonb,  -- fotos
  'assets/img/produtos/diversos/medidas/meio-fio.png',  -- imagem_medidas
  NULL,  -- volume_l
  NULL,  -- capacidade
  '"80 cm de comprimento × 30 cm de altura × 10 cm de espessura"'::jsonb,  -- medidas
  NULL,  -- medida_cm
  NULL,  -- peso_aprox_kg
  NULL,  -- tamanhos
  NULL,  -- opcoes
  20  -- ordem
)
ON CONFLICT (slug) DO UPDATE SET
  categoria_id = EXCLUDED.categoria_id,
  nome = EXCLUDED.nome,
  descricao = EXCLUDED.descricao,
  resumo_card = EXCLUDED.resumo_card,
  fotos = EXCLUDED.fotos,
  imagem_medidas = EXCLUDED.imagem_medidas,
  volume_l = EXCLUDED.volume_l,
  capacidade = EXCLUDED.capacidade,
  medidas = EXCLUDED.medidas,
  medida_cm = EXCLUDED.medida_cm,
  peso_aprox_kg = EXCLUDED.peso_aprox_kg,
  tamanhos = EXCLUDED.tamanhos,
  opcoes = EXCLUDED.opcoes,
  ordem = EXCLUDED.ordem,
  atualizado_em = NOW();

-- 5. Aplicações de cada produto
-- O Cavalete T fica sem aplicação até a empresa confirmar.
DELETE FROM produto_aplicacoes WHERE produto_id IN (SELECT id FROM produtos WHERE slug IN (
  'caixa-passagem-esgoto',
  'caixa-passagem-pluvial',
  'caixa-passagem-montagem',
  'prolongador-caixa-passagem',
  'fundo-caixa',
  'caixa-sifonada-31',
  'caixa-sifonada-63',
  'caixa-sifonada-90',
  'caixa-sifonada-124',
  'caixa-sifonada-216',
  'caixa-sifonada-288',
  'caixa-sifonada-360',
  'caixa-sifonada-432',
  'prolongador-caixa-sifonada',
  'chapeu-muro',
  'canaleta-u',
  'grelha-canaleta',
  'bloco-veneziana',
  'cavalete-t',
  'meio-fio'
));
INSERT INTO produto_aplicacoes (produto_id, aplicacao_id)
SELECT p.id, a.id
FROM (VALUES
  ('caixa-passagem-esgoto', 'esgoto'),
  ('caixa-passagem-pluvial', 'agua-pluvial-drenagem'),
  ('caixa-passagem-montagem', 'esgoto'),
  ('caixa-passagem-montagem', 'agua-pluvial-drenagem'),
  ('prolongador-caixa-passagem', 'esgoto'),
  ('prolongador-caixa-passagem', 'agua-pluvial-drenagem'),
  ('fundo-caixa', 'esgoto'),
  ('fundo-caixa', 'agua-pluvial-drenagem'),
  ('caixa-sifonada-31', 'esgoto'),
  ('caixa-sifonada-63', 'esgoto'),
  ('caixa-sifonada-90', 'esgoto'),
  ('caixa-sifonada-124', 'esgoto'),
  ('caixa-sifonada-216', 'esgoto'),
  ('caixa-sifonada-288', 'esgoto'),
  ('caixa-sifonada-360', 'esgoto'),
  ('caixa-sifonada-432', 'esgoto'),
  ('prolongador-caixa-sifonada', 'esgoto'),
  ('chapeu-muro', 'muros-acabamento'),
  ('canaleta-u', 'agua-pluvial-drenagem'),
  ('grelha-canaleta', 'agua-pluvial-drenagem'),
  ('bloco-veneziana', 'muros-acabamento'),
  ('meio-fio', 'pavimentacao')
) AS v (produto, aplicacao)
JOIN produtos p ON p.slug = v.produto
JOIN aplicacoes a ON a.slug = v.aplicacao;

COMMIT;

-- 6. Conferência. Esperado: 5, 9 e 6 produtos.
SELECT c.nome AS categoria, COUNT(p.id) AS produtos
FROM categorias c LEFT JOIN produtos p ON p.categoria_id = c.id
GROUP BY c.id, c.nome, c.ordem ORDER BY c.ordem;
