# Carrega o status HTTP e o código de erro que serão usados pelo tratamento global.
# Define a exceção usada para comunicar erros esperados da aplicação.

class AppError(Exception):
    # Guarda a mensagem e os metadados para construir a resposta ao cliente.
    def __init__(self, mensagem, status=400, codigo="ERRO_APLICACAO"):
        self.mensagem = mensagem
        self.status = status
        self.codigo = codigo
        super().__init__(mensagem)
