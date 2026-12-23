from ar_analyst.sql_tool import executar_sql

testes = [
    "SELECT * FROM faturas LIMIT 10",
    "SELECT * FROM clientes WHERE segmento = 'Tecnologia'",
    "DELETE FROM faturas",
    "SELECT * FROM sqlite_master LIMIT 5",
]

for query in testes:
    resultado = executar_sql(query)
    print(f"Query: {query}")
    print(f"Resultado: {resultado}\n")