import os

# Valores fictícios, sem conexão automática com banco durante a coleta.
os.environ.setdefault("DATABASE_URL", "postgresql://localhost/ecocaixas_test")
os.environ.setdefault("JWT_SECRET", "teste-local-segredo-longo-sem-valor-real-1234")
os.environ["DEBUG"] = "false"
