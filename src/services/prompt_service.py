# Prepara instruções, catálogo e histórico para a chamada ao provedor de IA.

from src.repositories.catalogo_repository import resumo_catalogo

# As instruções orientam o papel da IA e o formato esperado do JSON devolvido.
INSTRUCOES = """
Você é o assistente inicial da EcoCaixas. Faça triagem, pergunte o necessário e organize
as informações para um funcionário. Use somente o catálogo fornecido. Nunca invente
preços, medidas ou especificações. Não confirme orçamento nem adequação técnica.
Retorne JSON: {"resposta":"texto","triagem":{"necessidade":null,
"produto_interesse":null,"medidas_informadas":null,"sob_medida":null,
"informacoes_pendentes":[],"encaminhar_funcionario":true}}
"""

# Inclui as instruções, o catálogo, até oito itens do histórico e a mensagem atual.
def montar_prompt(mensagem, historico=None):
    # A primeira mensagem é do sistema e inclui o catálogo convertido para texto.
    mensagens = [{"role": "system", "content": INSTRUCOES + "\nCATÁLOGO: " + str(resumo_catalogo())}]
    # São aproveitados no máximo os oito itens mais recentes do histórico recebido.
    for item in (historico or [])[-8:]:
        mensagens.append({"role": item.role, "content": item.content})
    # A mensagem atual é acrescentada após o histórico como entrada do usuário.
    mensagens.append({"role": "user", "content": mensagem})
    return mensagens
