from src.repositories.catalogo_repository import resumo_catalogo

INSTRUCOES = """
Você é o assistente inicial da EcoCaixas. Faça triagem, pergunte o necessário e organize
as informações para um funcionário. Use somente o catálogo fornecido. Nunca invente
preços, medidas ou especificações. Não confirme orçamento nem adequação técnica.
Retorne JSON: {"resposta":"texto","triagem":{"necessidade":null,
"produto_interesse":null,"medidas_informadas":null,"sob_medida":null,
"informacoes_pendentes":[],"encaminhar_funcionario":true}}
"""

def montar_prompt(mensagem, historico=None):
    mensagens = [{"role": "system", "content": INSTRUCOES + "\nCATÁLOGO: " + str(resumo_catalogo())}]
    for item in (historico or [])[-8:]:
        mensagens.append({"role": item.role, "content": item.content})
    mensagens.append({"role": "user", "content": mensagem})
    return mensagens
