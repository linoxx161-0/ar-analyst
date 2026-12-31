"""Function Calling genérico: o LLM gera o SQL, esta função valida e executa."""

import duckdb
import sqlglot

DB_PATH = "data/ar_analyst.duckdb"
TABELAS_PERMITIDAS = {"clientes", "faturas"}
LIMITE_MAXIMO_LINHAS = 100


def validar_query(query: str) -> None:
    """Levanta ValueError se a query não for um SELECT seguro."""
    try:
        parsed = sqlglot.parse_one(query, dialect="duckdb")
    except Exception as e:
        raise ValueError(f"SQL inválido: {e}")

    # Camada 1: só SELECT é permitido
    if parsed.key != "select":
        raise ValueError("Apenas consultas SELECT são permitidas")

    # Camada 2: allowlist de tabelas
    tabelas_na_query = {t.name.lower() for t in parsed.find_all(sqlglot.exp.Table)}
    tabelas_nao_permitidas = tabelas_na_query - TABELAS_PERMITIDAS
    if tabelas_nao_permitidas:
        raise ValueError(f"Tabelas não permitidas: {tabelas_nao_permitidas}")

    # Camada 3: LIMIT obrigatório
    if not parsed.find(sqlglot.exp.Limit):
        raise ValueError("A consulta precisa ter uma cláusula LIMIT")


def executar_sql(query: str) -> dict:
    """Valida e executa uma consulta SQL de leitura no banco."""
    try:
        validar_query(query)
    except ValueError as e:
        return {"erro": str(e), "sucesso": False}

    # Camada 4: conexão read-only (já existia)
    con = duckdb.connect(DB_PATH, read_only=True)
    try:
        resultado = con.sql(query).fetchall()
        colunas = [desc[0] for desc in con.sql(query).description]
    except duckdb.Error as e:
        return {"sucesso": False, "erro": f"Erro ao executar o SQL: {e}"}
    finally:
        con.close()
    return {
        "sucesso": True,
        "colunas": colunas,
        "linhas": resultado,
        "quantidade": len(resultado),
    }


TOOLS_SCHEMA_SQL = [
    {
        "type": "function",
        "function": {
            "name": "executar_sql",
            "description": (
                "Executa uma consulta SQL SELECT no banco do AR Analyst. "
                "A query DEVE incluir uma cláusula LIMIT."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "A consulta SQL SELECT, incluindo LIMIT"}
                },
                "required": ["query"],
            },
        },
    }
]

FUNCOES_SQL = {
    "executar_sql": executar_sql,
}