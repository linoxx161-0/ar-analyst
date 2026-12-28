"""Perguntas com a query SQL gabarito, para avaliar se o SQL gerado pelo LLM
chega ao mesmo resultado, mesmo que escrito de forma diferente."""

SQL_GOLDEN_DATASET = [
    {
        "pergunta": "quantos clientes do segmento Tecnologia têm faturas vencidas?",
        "sql_gabarito": """
            SELECT COUNT(DISTINCT c.cliente_id)
            FROM clientes c
            JOIN faturas f ON c.cliente_id = f.cliente_id
            WHERE c.segmento = 'Tecnologia' AND f.status = 'vencida'
        """,
    },
]