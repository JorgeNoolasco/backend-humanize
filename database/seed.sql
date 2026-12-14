-- Somente dados fictícios para desenvolvimento.
-- ON CONFLICT evita duplicar aplicações quando o arquivo é executado novamente.
INSERT INTO aplicacoes(nome,descricao) VALUES
('Drenagem','Aplicação demonstrativa'),('Instalação hidráulica','Aplicação demonstrativa'),('Obras','Aplicação demonstrativa')
ON CONFLICT(nome) DO NOTHING;
-- O mesmo mecanismo mantém os nomes das categorias sem duplicatas.
INSERT INTO categorias(nome,descricao) VALUES
('Caixas','Caixas pré-moldadas'),('Canaletas','Canaletas pré-moldadas'),('Acessórios','Acessórios')
ON CONFLICT(nome) DO NOTHING;
-- SELECT obtém a categoria pelo nome; NOT EXISTS evita inserir o produto duas vezes.
-- O produto é fictício e não substitui os dados que ainda devem vir da empresa.
INSERT INTO produtos(categoria_id,nome,descricao,especificacoes)
SELECT id,'Produto demonstrativo - Caixa de passagem',
'Produto fictício para testar o catálogo. Confirmar especificações com a empresa.',
'{"demonstracao":true}'::jsonb FROM categorias WHERE nome='Caixas'
AND NOT EXISTS(SELECT 1 FROM produtos WHERE nome='Produto demonstrativo - Caixa de passagem');
-- Crie o administrador com senha definida localmente usando o procedimento do README.
