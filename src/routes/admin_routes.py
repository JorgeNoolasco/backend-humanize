from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict
from src.middlewares.autorizar import exigir_admin
from src.validators.admin_validator import ProdutoInput, CategoriaInput, UsuarioInput
from src.repositories import admin_repository as repo
from src.config.db import get_db
from src.middlewares.autenticar import usuario_atual
from src.utils.app_error import AppError

router = APIRouter(dependencies=[Depends(exigir_admin)])


class AtivoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ativo: bool


@router.post("/produtos", status_code=201)
def post_produto(payload: ProdutoInput): return repo.criar_produto(payload.model_dump())


@router.put("/produtos/{produto_id}")
def put_produto(produto_id: int, payload: ProdutoInput): return repo.editar_produto(produto_id, payload.model_dump())


@router.delete("/produtos/{produto_id}", status_code=204)
def delete_produto(produto_id: int):
    repo.status_produto(produto_id, False)
    return Response(status_code=204)


@router.patch("/produtos/{produto_id}/status", status_code=204)
def status_produto(produto_id: int, payload: AtivoInput):
    repo.status_produto(produto_id, payload.ativo)
    return Response(status_code=204)


@router.post("/categorias", status_code=201)
def post_categoria(payload: CategoriaInput): return repo.criar_categoria(payload.model_dump())


@router.put("/categorias/{categoria_id}")
def put_categoria(categoria_id: int, payload: CategoriaInput): return repo.criar_categoria(payload.model_dump(), categoria_id)


@router.post("/usuarios", status_code=201)
def post_usuario(payload: UsuarioInput): return repo.criar_usuario(payload.model_dump())


@router.get("/usuarios")
def get_usuarios():
    with get_db() as conn:
        return conn.execute("SELECT id,nome,email,perfil,ativo,criado_em FROM usuarios ORDER BY nome,id").fetchall()


@router.patch("/usuarios/{usuario_id}")
def patch_usuario(usuario_id: int, payload: AtivoInput, usuario=Depends(usuario_atual)):
    if usuario_id == usuario["id"] and not payload.ativo:
        raise AppError("Não é possível desativar a própria conta.", 400, "VALIDACAO")
    with get_db() as conn:
        # Bloqueio serializa desativações concorrentes de administradores.
        conn.execute("SELECT id FROM usuarios WHERE perfil='admin' AND ativo FOR UPDATE").fetchall()
        alvo = conn.execute("SELECT id,nome,email,perfil,ativo FROM usuarios WHERE id=%s FOR UPDATE",(usuario_id,)).fetchone()
        if not alvo: raise AppError("Usuário não encontrado.",404,"NAO_ENCONTRADO")
        if not payload.ativo and alvo["perfil"] == "admin" and alvo["ativo"]:
            n = conn.execute("SELECT count(*) AS n FROM usuarios WHERE perfil='admin' AND ativo").fetchone()["n"]
            if n <= 1: raise AppError("Não é possível desativar o último administrador.",400,"VALIDACAO")
        alvo["ativo"] = payload.ativo
        conn.execute("UPDATE usuarios SET ativo=%s WHERE id=%s",(payload.ativo,usuario_id))
        conn.commit()
        return alvo
