"""Define a exceção usada para comunicar erros esperados da API."""

# Carrega o status HTTP e o código de erro que serão usados pelo tratamento global.
# Define a exceção usada para comunicar erros esperados da aplicação.


class AppError(Exception):
    # Guarda a mensagem e os metadados para construir a resposta ao cliente.
    """Transporta mensagem segura, status HTTP e código de um erro esperado."""

    def __init__(self, mensagem, status=400, codigo="ERRO_APLICACAO", headers=None):
        """Guarda a mensagem e os metadados HTTP do erro esperado.

        Args:
            mensagem: Texto da mensagem ou mensagem complementar, conforme a operação.
            status: Código HTTP associado ao erro.
            codigo: Código estável que identifica o erro na API.
        """

        self.mensagem = mensagem
        self.status = status
        self.codigo = codigo
        self.headers = headers or {}
        super().__init__(mensagem)
