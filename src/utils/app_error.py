class AppError(Exception):
    def __init__(self, mensagem, status=400, codigo="ERRO_APLICACAO"):
        self.mensagem = mensagem
        self.status = status
        self.codigo = codigo
        super().__init__(mensagem)
