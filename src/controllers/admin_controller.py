# Encaminha os dados validados de operações administrativas ao repositório.

from src.repositories import admin_repository as repo

# Converte o modelo validado em dicionário e encaminha a criação ao repositório.
def criar_produto(payload): return repo.criar_produto(payload.model_dump())
# Encaminha o identificador e os campos validados para atualização.
def editar_produto(produto_id, payload): return repo.editar_produto(produto_id, payload.model_dump())
# Encaminha os campos validados da categoria ao repositório.
def criar_categoria(payload): return repo.criar_categoria(payload.model_dump())
# Encaminha os campos validados do usuário ao repositório.
def criar_usuario(payload): return repo.criar_usuario(payload.model_dump())
