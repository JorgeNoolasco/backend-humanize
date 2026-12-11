from src.repositories import admin_repository as repo

def criar_produto(payload): return repo.criar_produto(payload.model_dump())
def editar_produto(produto_id, payload): return repo.editar_produto(produto_id, payload.model_dump())
def criar_categoria(payload): return repo.criar_categoria(payload.model_dump())
def criar_usuario(payload): return repo.criar_usuario(payload.model_dump())
