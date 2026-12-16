"""Endpoints HTTP; regras e acesso ao banco residem nas camadas apropriadas."""

# O roteador centraliza os caminhos; as dependências validam acesso e entradas.
from fastapi import APIRouter, Depends, Header, Query, Request
from src.config.env import settings
from src.controllers import chat_controller as chat
from src.controllers.auth_controller import autenticar
from src.middlewares.autenticar import usuario_atual
from src.middlewares.autorizar import exigir_admin
from src.middlewares.limite_chat import limitar, ip_request
from src.controllers import (
    admin_controller as admin,
    catalogo_controller as catalogo,
    solicitacoes_controller as solicitacoes,
)
from src.services import internal_service
from src.utils.app_error import AppError
from src.validators.admin_validator import (
    ProdutoInput,
    ProdutoPatch,
    CategoriaInput,
    UsuarioInput,
)
from src.validators.auth_validator import LoginInput
from src.validators.chat_validator import Consentimento, Contato, Mensagem
from src.validators.solicitacao_validator import SolicitacaoInput, SolicitacaoPatch

# Todas as rotas deste roteador recebem o prefixo /api.
api_router = APIRouter(prefix="/api")


# SISTEMA E DISPONIBILIDADE


@api_router.get("/health", tags=["Saúde"])
def health():
    """Informa se a aplicação HTTP está disponível.

    Returns:
        Dicionário de disponibilidade da aplicação.
    """

    return {"status": "ok"}


@api_router.get("/health/ready", include_in_schema=False, tags=["Saúde"])
def readiness(usuario=Depends(usuario_atual)):
    """Verifica o acesso ao banco para um usuário autenticado.

    Args:
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Dicionário de prontidão após a consulta ao banco.
    """

    return internal_service.readiness()


def legacy_health():
    """Mantém a verificação de saúde no caminho legado.

    Returns:
        Dicionário de disponibilidade no caminho legado.
    """

    return {"status": "ok"}


# AUTENTICAÇÃO


@api_router.post("/auth/login", tags=["Autenticação"])
def post_login(payload: LoginInput, request: Request):
    """Limita tentativas e autentica as credenciais recebidas.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
        request: Requisição HTTP recebida pela aplicação.

    Returns:
        Token de acesso JWT e seu tipo.
    """

    # O limite é aplicado antes de verificar as credenciais.
    limitar("login:" + ip_request(request), settings.login_rate_limit_per_hour)
    return autenticar(payload)


@api_router.get("/auth/eu", tags=["Autenticação"])
@api_router.get("/auth/me", tags=["Autenticação"])
def eu(usuario=Depends(usuario_atual)):
    """Devolve os dados públicos do usuário interno autenticado.

    Args:
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Dados de identificação e perfil do usuário autenticado.
    """

    return usuario


# CATÁLOGO DE PRODUTOS


@api_router.get("/catalogo/aplicacoes", tags=["Catálogo"])
def aplicacoes():
    """Lista as aplicações ativas do catálogo.

    Returns:
        Lista de aplicações ativas.
    """

    return catalogo.aplicacoes()


@api_router.get("/catalogo/categorias", tags=["Catálogo"])
def categorias():
    """Lista as categorias ativas do catálogo.

    Returns:
        Lista de categorias ativas.
    """

    return catalogo.categorias()


@api_router.get("/catalogo/produtos", tags=["Catálogo"])
def produtos(
    categoria_id: int | None = None,
    aplicacao_id: int | None = None,
    categoria: str | None = None,
    aplicacao: str | None = None,
    busca: str | None = Query(default=None, max_length=100),
):
    """Lista produtos ativos aplicando os filtros informados.

    Args:
        categoria_id: Identificador opcional de categoria.
        aplicacao_id: Identificador opcional de aplicação.
        categoria: Slug opcional da categoria.
        aplicacao: Slug opcional da aplicação.
        busca: Texto opcional para filtrar nome ou descrição.

    Returns:
        Lista de produtos que atendem aos filtros.
    """

    return catalogo.produtos(categoria_id, aplicacao_id, busca, categoria, aplicacao)


@api_router.get("/catalogo/comparar", tags=["Catálogo"])
def comparar(produtos: str | None = None, ids: list[int] | None = Query(default=None)):
    """Compara dois ou três produtos ativos da mesma categoria.

    Args:
        produtos: Referências dos produtos informados para comparação.
        ids: Identificadores informados para a operação.

    Returns:
        Lista dos produtos autorizados para comparação.

    Raises:
        AppError: se a seleção for inválida ou um produto não existir.
    """

    return catalogo.comparar(produtos, ids)


@api_router.get("/catalogo/produtos/{slug}", tags=["Catálogo"])
def produto(slug: str):
    """Consulta um produto ativo pelo slug ou identificador.

    Args:
        slug: Identificador textual usado no catálogo.

    Returns:
        Dados do produto encontrado.

    Raises:
        AppError: se o produto ativo não for encontrado.
    """

    return catalogo.produto(slug)


# CHATBOT HUMANIZE


@api_router.post("/chat/mensagens", tags=["Chat"])
def chat_legado():
    """Rejeita a rota antiga que não utiliza credencial de sessão.

    Raises:
        AppError: sempre, pois a rota exige o fluxo de sessão.
    """

    raise AppError("Crie uma sessão de chat para continuar.", 410, "SESSAO_OBRIGATORIA")


# SESSÕES DE ATENDIMENTO


@api_router.post("/chat/sessoes", tags=["Chat"])
def criar_sessao(request: Request):
    """Cria uma sessão após aplicar o limite de requisições por origem.

    Args:
        request: Requisição HTTP recebida pela aplicação.

    Returns:
        Identificador, credencial e etapa inicial da sessão.

    Raises:
        AppError: se o limite de criação de sessões for atingido.
    """

    # A criação de sessões também possui limite persistente por origem.
    limitar("chat-criar:" + ip_request(request), settings.chat_rate_limit_per_hour)
    return chat.criar()


@api_router.post(
    "/chat/sessoes/{sid}/consentimento",
    tags=["Chat"],
    summary="Aceitar ou recusar o aviso de privacidade",
    description=(
        "Obrigatório após criar a sessão e antes de enviar contato ou mensagens. "
        "Envie X-Session-Token e {\"consentimento\": true}. O aceite registra data e versão do aviso; "
        "com CHAT_CONTACT_STAGE=before_ai, avança para coleta_dados. A recusa encerra a sessão."
    ),
)
def consentir(
    sid: str, payload: Consentimento, x_session_token: str | None = Header(default=None)
):
    """Registra consentimento e avan?a ou encerra a sess?o na etapa de aviso.

    Args:
        sid: Identificador da sessão de chat.
        payload: Modelo Pydantic com os dados recebidos e validados.
        x_session_token: Credencial da sessão enviada no cabeçalho HTTP.

    Returns:
        Etapa e mensagem correspondentes à decisão.
    """

    return chat.consentir(sid, x_session_token, payload)


@api_router.post(
    "/chat/sessoes/{sid}/contato",
    tags=["Chat"],
    summary="Registrar contato após o consentimento",
    description=(
        "Requer X-Session-Token. Com CHAT_CONTACT_STAGE=before_ai, chame primeiro "
        "POST /api/chat/sessoes/{sid}/consentimento e envie nome_cliente e telefone "
        "quando a etapa for coleta_dados; o contato avança para conversa. "
        "Não exige disponibilidade da IA. Etapa incompatível retorna 409 ETAPA_INVALIDA."
    ),
)
def contato(
    sid: str, payload: Contato, x_session_token: str | None = Header(default=None)
):
    """Recebe o contato exigido pela etapa atual da sessão.

    Args:
        sid: Identificador da sessão de chat.
        payload: Modelo Pydantic com os dados recebidos e validados.
        x_session_token: Credencial da sessão enviada no cabeçalho HTTP.

    Returns:
        Etapa e mensagem após registrar o contato.
    """

    return chat.contato(sid, x_session_token, payload)


@api_router.put("/chat/sessoes/{sid}/contato", tags=["Chat"])
def corrigir_contato(
    sid: str, payload: Contato, x_session_token: str | None = Header(default=None)
):
    """Solicita a atualização explícita do contato de uma sessão.

    Args:
        sid: Identificador da sessão de chat.
        payload: Modelo Pydantic com os dados recebidos e validados.
        x_session_token: Credencial da sessão enviada no cabeçalho HTTP.

    Returns:
        Etapa e mensagem após atualizar o contato.
    """

    return chat.contato(sid, x_session_token, payload, True)


@api_router.post("/chat/sessoes/{sid}/mensagens", tags=["Chat"])
def mensagem(
    sid: str,
    payload: Mensagem,
    request: Request,
    x_session_token: str | None = Header(default=None),
    idempotency_key: str | None = Header(default=None),
):
    """Processa uma mensagem de chat após aplicar o limite de requisições.

    Args:
        sid: Identificador da sessão de chat.
        payload: Modelo Pydantic com os dados recebidos e validados.
        request: Requisição HTTP recebida pela aplicação.
        x_session_token: Credencial da sessão enviada no cabeçalho HTTP.
        idempotency_key: Chave opcional usada para identificar reenvios.

    Returns:
        Resposta da IA, triagem validada e estado da sessão.

    Raises:
        AppError: se a sessão, o limite, a mensagem ou a integração forem inválidos.
    """

    # O limite adicional não substitui o contador de mensagens por sessão.
    limitar("chat:" + ip_request(request), settings.chat_rate_limit_per_hour)
    return chat.mensagem(sid, x_session_token, payload, idempotency_key)


@api_router.post("/chat/sessoes/{sid}/encaminhar", tags=["Chat"])
def encaminhar(sid: str, x_session_token: str | None = Header(default=None)):
    """Transfere a sessão para o atendimento humano.

    Args:
        sid: Identificador da sessão de chat.
        x_session_token: Credencial da sessão enviada no cabeçalho HTTP.

    Returns:
        Estado da sessão encaminhada para contato humano.
    """

    return chat.encaminhar(sid, x_session_token)


# SOLICITAÇÕES


@api_router.post("/solicitacoes", tags=["Solicitações"])
def criar_solicitacao(
    payload: SolicitacaoInput,
    request: Request,
    idempotency_key: str | None = Header(default=None, max_length=128),
):
    """Cria uma solicitação pública com proteção de idempotência.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
        request: Requisição HTTP recebida pela aplicação.
        idempotency_key: Chave obrigatória usada para identificar reenvios.

    Returns:
        Dados resumidos da solicitação criada ou já registrada.

    Raises:
        AppError: se a chave de idempotência for inválida ou a operação falhar.
    """

    # O formulário público também é protegido antes de criar a solicitação.
    limitar(
        "solicitacao:" + ip_request(request), settings.solicitacao_rate_limit_per_hour
    )
    if (
        idempotency_key is None
        or len(idempotency_key) < 16
        or not idempotency_key.isascii()
    ):
        raise AppError("Chave de idempotência inválida.", 422, "IDEMPOTENCIA_INVALIDA")
    return solicitacoes.criar(payload, idempotency_key)


@api_router.get("/solicitacoes", tags=["Solicitações"])
def listar_solicitacoes(usuario=Depends(usuario_atual)):
    """Lista dados administrativos sem expor telefone e e-mail.

    Args:
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Lista administrativa resumida sem telefone ou e-mail.
    """

    return solicitacoes.listar()


@api_router.get("/solicitacoes/contagem", tags=["Solicitações"])
def contagem(usuario=Depends(usuario_atual)):
    """Retorna as quantidades de solicitações por status.

    Args:
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Quantidades de solicitações por status.
    """

    return solicitacoes.contagem()


@api_router.get("/solicitacoes/{solicitacao_id}", tags=["Solicitações"])
def obter_solicitacao(solicitacao_id: int, usuario=Depends(usuario_atual)):
    """Obtém o detalhe autorizado de uma solicitação.

    Args:
        solicitacao_id: Identificador numérico da solicitação.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Detalhe com contato, relatório e dados administrativos.
    """

    return solicitacoes.obter(solicitacao_id)


@api_router.patch("/solicitacoes/{solicitacao_id}", tags=["Solicitações"])
def atualizar_solicitacao(
    solicitacao_id: int, payload: SolicitacaoPatch, usuario=Depends(usuario_atual)
):
    """Atualiza os campos administrativos permitidos de uma solicitação.

    Args:
        solicitacao_id: Identificador numérico da solicitação.
        payload: Modelo Pydantic com os dados recebidos e validados.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Detalhe atualizado da solicitação.
    """

    if "responsavel_id" in payload.model_fields_set and usuario.get("perfil") != "admin":
        raise AppError("Atribuicao permitida somente ao administrador.", 403, "ACESSO_NEGADO")
    return solicitacoes.atualizar(solicitacao_id, payload)


# RELATÓRIOS


# O relatório é devolvido no detalhe autorizado da solicitação.


# ADMINISTRAÇÃO


@api_router.get(
    "/admin/equipe",
    tags=["Administração"],
    summary="Listar funcionários ativos para atribuição",
    description="Acesso exclusivo a administradores. Retorna somente id e nome de funcionários ativos.",
)
def admin_equipe(usuario=Depends(exigir_admin)):
    return admin.equipe()


@api_router.get("/admin/produtos", tags=["Administração"])
def admin_produtos(usuario=Depends(exigir_admin)):
    """Lista produtos para um administrador, incluindo os ocultos.

    Args:
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Lista administrativa de produtos ativos e ocultos.
    """

    return admin.produtos()


@api_router.post("/admin/produtos", tags=["Administração"])
def criar_produto(payload: ProdutoInput, usuario=Depends(exigir_admin)):
    """Cadastra um produto por solicitação de um administrador.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Dados do produto cadastrado.
    """

    return admin.criar_produto(payload)


@api_router.put("/admin/produtos/{produto_id}", tags=["Administração"])
def editar_produto(
    produto_id: int, payload: ProdutoInput, usuario=Depends(exigir_admin)
):
    """Substitui os dados de um produto existente.

    Args:
        produto_id: Identificador numérico do produto.
        payload: Modelo Pydantic com os dados recebidos e validados.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Dados do produto atualizado.
    """

    return admin.editar_produto(produto_id, payload)


@api_router.patch("/admin/produtos/{produto_id}", tags=["Administração"])
def ativar_produto(
    produto_id: int, payload: ProdutoPatch, usuario=Depends(exigir_admin)
):
    """Altera a visibilidade de um produto no catálogo.

    Args:
        produto_id: Identificador numérico do produto.
        payload: Modelo Pydantic com os dados recebidos e validados.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Dados do produto após alterar a visibilidade.
    """

    return admin.ativar(produto_id, payload)


@api_router.post("/admin/categorias", tags=["Administração"])
def criar_categoria(payload: CategoriaInput, usuario=Depends(exigir_admin)):
    """Cadastra uma categoria para o catálogo.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Identificador e dados da categoria criada.
    """

    return admin.criar_categoria(payload)


@api_router.post("/admin/usuarios", tags=["Administração"])
def criar_usuario(payload: UsuarioInput, usuario=Depends(exigir_admin)):
    """Cadastra um usuário interno com o perfil informado.

    Args:
        payload: Modelo Pydantic com os dados recebidos e validados.
        usuario: Dados do usuário autenticado fornecidos pela dependência de segurança.

    Returns:
        Identificador e dados públicos do usuário criado.
    """

    return admin.criar_usuario(payload)


# WHATSAPP


# O link do cliente integra o detalhe autorizado da solicitação.


# ROTINAS INTERNAS


@api_router.get("/internal/limpar-sessoes", include_in_schema=False, tags=["Interno"])
def limpar_sessoes(request: Request):
    """Encaminha a rotina protegida de limpeza de sessões expiradas.

    Args:
        request: Requisição HTTP recebida pela aplicação.

    Returns:
        Dicionário de confirmação da limpeza.
    """

    return internal_service.limpar_sessoes(request.headers.get("authorization", ""))
