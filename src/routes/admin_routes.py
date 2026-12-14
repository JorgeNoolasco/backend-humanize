# Define rotas administrativas e exige o perfil de administrador em todas elas.

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict
from src.middlewares.autorizar import exigir_admin
from src.validators.admin_validator import ProdutoInput, CategoriaInput, UsuarioInput
from src.controllers import admin_controller as repo
from src.middlewares.autenticar import usuario_atual
from src.utils.app_error import AppError

router = APIRouter(dependencies=[Depends(exigir_admin)])


# Aceita apenas o campo que ativa ou desativa um registro.
class AtivoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ativo: bool


# Recebe os dados de um produto novo e devolve o registro criado.
@router.post("/produtos", status_code=201)
def post_produto(payload: ProdutoInput): return repo.criar_produto(payload.model_dump())


# Substitui os campos de um produto existente.
@router.put("/produtos/{produto_id}")
def put_produto(produto_id: int, payload: ProdutoInput): return repo.editar_produto(produto_id, payload.model_dump())


# Desativa o produto, preservando referências existentes no banco.
@router.delete("/produtos/{produto_id}", status_code=204)
def delete_produto(produto_id: int):
    repo.status_produto(produto_id, False)
    return Response(status_code=204)


# Ativa ou desativa o produto conforme o campo recebido.
@router.patch("/produtos/{produto_id}/status", status_code=204)
def status_produto(produto_id: int, payload: AtivoInput):
    repo.status_produto(produto_id, payload.ativo)
    return Response(status_code=204)


# Cria uma categoria a partir dos dados validados.
@router.post("/categorias", status_code=201)
def post_categoria(payload: CategoriaInput): return repo.criar_categoria(payload.model_dump())


# Atualiza nome e descrição da categoria informada.
@router.put("/categorias/{categoria_id}")
def put_categoria(categoria_id: int, payload: CategoriaInput): return repo.criar_categoria(payload.model_dump(), categoria_id)


# Cria um usuário pelo fluxo restrito a administradores.
@router.post("/usuarios", status_code=201)
def post_usuario(payload: UsuarioInput): return repo.criar_usuario(payload.model_dump())


# Lista os usuários sem incluir os hashes de senha.
@router.get("/usuarios")
def get_usuarios():
    return repo.listar_usuarios()


# Altera a situação do usuário e protege a própria conta e o último admin ativo.
@router.patch("/usuarios/{usuario_id}")
def patch_usuario(usuario_id: int, payload: AtivoInput, usuario=Depends(usuario_atual)):
    return repo.atualizar_usuario(usuario_id, payload.ativo, usuario)
