from fastapi import APIRouter, Depends
from src.middlewares.autenticar import usuario_atual
from src.middlewares.autorizar import exigir_admin
from src.validators.admin_validator import ProdutoInput, CategoriaInput, UsuarioInput
from src.controllers.admin_controller import criar_produto, editar_produto, criar_categoria, criar_usuario

router = APIRouter(dependencies=[Depends(usuario_atual), Depends(exigir_admin)])

@router.post("/produtos")
def post_produto(payload: ProdutoInput): return criar_produto(payload)

@router.put("/produtos/{produto_id}")
def put_produto(produto_id: int, payload: ProdutoInput): return editar_produto(produto_id, payload)

@router.post("/categorias")
def post_categoria(payload: CategoriaInput): return criar_categoria(payload)

@router.post("/usuarios")
def post_usuario(payload: UsuarioInput): return criar_usuario(payload)
