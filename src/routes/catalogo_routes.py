# Expõe as consultas públicas do catálogo e a comparação de produtos.

from fastapi import APIRouter, Depends
from src.controllers import catalogo_controller as repo
from src.utils.app_error import AppError
from src.middlewares.autenticar import usuario_atual_opcional

router = APIRouter()


# Remove o campo interno ativo da representação detalhada de um produto.
def detalhe(produto):
    return {k: v for k, v in produto.items() if k != "ativo"}


# Retira descrição completa e características para formar a listagem compacta.
def resumo(produto):
    return {k: v for k, v in detalhe(produto).items() if k not in ("descricao", "caracteristicas")}


# Retorna as aplicações disponíveis no catálogo.
@router.get("/aplicacoes")
def get_aplicacoes(): return repo.listar_aplicacoes()


# Retorna as categorias ativas do catálogo.
@router.get("/categorias")
def get_categorias(): return repo.listar_categorias()


# Lista produtos com filtros e permite incluir inativos somente ao administrador.
@router.get("/produtos")
def get_produtos(aplicacao: str | None = None, categoria: int | None = None, busca: str | None = None,
                 incluir_inativos: bool = False, usuario=Depends(usuario_atual_opcional)):
    if incluir_inativos and (not usuario or usuario["perfil"] != "admin"):
        raise AppError("Acesso negado.", 403, "SEM_PERMISSAO")
    return [resumo(p) for p in repo.listar_produtos(categoria, aplicacao, busca, incluir_inativos)]


# Exige dois ou três IDs distintos, existentes, ativos e da mesma categoria.
@router.get("/produtos/comparar")
def get_comparar(ids: str):
    try:
        ids_list = [int(x) for x in ids.split(",")]
        if len(ids_list) not in (2, 3) or len(set(ids_list)) != len(ids_list) or min(ids_list) < 1:
            raise ValueError()
    except ValueError:
        raise AppError("Informe dois ou três IDs distintos.", 400, "VALIDACAO")
    produtos = repo.buscar_por_ids(ids_list)
    if len(produtos) != len(ids_list) or len({p["categoria"]["id"] for p in produtos}) != 1:
        raise AppError("Produtos inválidos ou de categorias diferentes.", 400, "VALIDACAO")
    por_id = {p["id"]: p for p in produtos}
    return [detalhe(por_id[i]) for i in ids_list]


# Busca o detalhe; um administrador autenticado também pode visualizar inativos.
@router.get("/produtos/{produto_id}")
def get_produto(produto_id: int, usuario=Depends(usuario_atual_opcional)):
    admin = bool(usuario and usuario["perfil"] == "admin")
    produto = next((p for p in repo.listar_produtos(incluir_inativos=admin) if p["id"] == produto_id), None)
    if not produto:
        raise AppError("Produto não encontrado.", 404, "NAO_ENCONTRADO")
    return detalhe(produto)
