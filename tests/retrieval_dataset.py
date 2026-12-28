"""Perguntas com o chunk que a busca DEVERIA encontrar, para avaliar a qualidade do retrieval."""

RETRIEVAL_DATASET = [
    {
        "pergunta": "o que fazer com cliente que não paga há muito tempo?",
        "chunk_esperado": 4,  # fala de "inadimplentes há mais de 90 dias"
    },
    {
        "pergunta": "cliente atrasou o pagamento há um mês, o que acontece?",
        "chunk_esperado": 1,  # fala de "até 30 dias, lembrete automático"
    },
    {
        "pergunta": "limite de valor para não precisar de cobrança judicial",
        "chunk_esperado": 5,  # fala de "R$ 500,00"
    },
]