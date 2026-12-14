from fastapi import APIRouter, Depends
from src.repositories import catalogo_repository as repo
from src.utils.app_error import AppError
from src.middlewares.autenticar import usuario_atual_opcional

router = APIRouter()


def detalhe(produto):
    return {k: v for k, v in produto.items() if k != "ativo"}


def resumo(produto):
    return {k: v for k, v in detalhe(produto).items() if k not in ("descricao", "caracteristicas")}


@router.get("/aplicacoes")
def get_aplicacoes(): return repo.listar_aplicacoes()


@router.get("/categorias")
def get_categorias(): return repo.listar_categorias()


@router.get("/produtos")
def get_produtos(aplicacao: str | None = None, categoria: int | None = None, busca: str | None = None,
                 incluir_inativos: bool = False, usuario=Depends(usuario_atual_opcional)):
    if incluir_inativos and (not usuario or usuario["perfil"] != "admin"):
        raise AppError("Acesso negado.", 403, "SEM_PERMISSAO")
    return [resumo(p) for p in repo.listar_produtos(categoria, aplicacao, busca, incluir_inativos)]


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


@router.get("/produtos/{produto_id}")
def get_produto(produto_id: int, usuario=Depends(usuario_atual_opcional)):
    admin = bool(usuario and usuario["perfil"] == "admin")
    produto = next((p for p in repo.listar_produtos(incluir_inativos=admin) if p["id"] == produto_id), None)
    if not produto:
        raise AppError("Produto não encontrado.", 404, "NAO_ENCONTRADO")
    return detalhe(produto)
