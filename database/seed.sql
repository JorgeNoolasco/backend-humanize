-- Somente dados fictícios para desenvolvimento.
INSERT INTO aplicacoes(nome,descricao) VALUES
('Drenagem','Aplicação demonstrativa'),('Instalação hidráulica','Aplicação demonstrativa'),('Obras','Aplicação demonstrativa')
ON CONFLICT(nome) DO NOTHING;
INSERT INTO categorias(nome,descricao) VALUES
('Caixas','Caixas pré-moldadas'),('Canaletas','Canaletas pré-moldadas'),('Acessórios','Acessórios')
ON CONFLICT(nome) DO NOTHING;
INSERT INTO produtos(categoria_id,nome,descricao,especificacoes)
SELECT id,'Produto demonstrativo - Caixa de passagem',
'Produto fictício para testar o catálogo. Confirmar especificações com a empresa.',
'{"demonstracao":true}'::jsonb FROM categorias WHERE nome='Caixas'
AND NOT EXISTS(SELECT 1 FROM produtos WHERE nome='Produto demonstrativo - Caixa de passagem');
-- Crie o administrador com senha definida localmente usando o procedimento do README.
