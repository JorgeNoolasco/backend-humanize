# Define rotas administrativas e exige o perfil de administrador em todas elas.

from fastapi import APIRouter, Depends
from src.middlewares.autenticar import usuario_atual
from src.middlewares.autorizar import exigir_admin
from src.validators.admin_validator import ProdutoInput, CategoriaInput, UsuarioInput
from src.controllers.admin_controller import criar_produto, editar_produto, criar_categoria, criar_usuario

# Essas dependências são executadas para todas as rotas administrativas deste arquivo.
router = APIRouter(dependencies=[Depends(usuario_atual), Depends(exigir_admin)])

# Recebe o modelo validado e solicita a criação do produto.
@router.post("/produtos")
def post_produto(payload: ProdutoInput): return criar_produto(payload)

# Recebe o identificador e os dados para editar o produto.
@router.put("/produtos/{produto_id}")
def put_produto(produto_id: int, payload: ProdutoInput): return editar_produto(produto_id, payload)

# Cria uma categoria a partir dos dados validados.
@router.post("/categorias")
def post_categoria(payload: CategoriaInput): return criar_categoria(payload)

# Cria um usuário pelo fluxo restrito a administradores.
@router.post("/usuarios")
def post_usuario(payload: UsuarioInput): return criar_usuario(payload)
