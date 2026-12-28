import asyncio

import duckdb

from ar_analyst.camada_semantica import CAMADA_SEMANTICA
from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.sql_tool import FUNCOES_SQL, TOOLS_SCHEMA_SQL
from tests.sql_golden_dataset import SQL_GOLDEN_DATASET

DB_PATH = "data/ar_analyst.duckdb"


def rodar_query_gabarito(sql: str):
    con = duckdb.connect(DB_PATH, read_only=True)
    resultado = con.sql(sql).fetchall()
    con.close()
    return resultado


def test_execution_accuracy():
    settings = load_settings()
    llm = LLMClient(settings, timeout=90, max_retries=2)

    sql_gerado_capturado = {}
    original_executar = FUNCOES_SQL["executar_sql"]

    def executar_sql_espiao(query: str) -> dict:
        sql_gerado_capturado["query"] = query
        return original_executar(query)

    funcoes_com_espiao = {"executar_sql": executar_sql_espiao}

    for item in SQL_GOLDEN_DATASET:
        pergunta = f"{CAMADA_SEMANTICA}\n\nPergunta: {item['pergunta']}"
        asyncio.run(llm.ask_with_tools(pergunta, tools=TOOLS_SCHEMA_SQL, funcoes=funcoes_com_espiao))

        resultado_gabarito = rodar_query_gabarito(item["sql_gabarito"])
        resultado_llm = rodar_query_gabarito(sql_gerado_capturado["query"])

        print(f"\nPergunta: {item['pergunta']}")
        print(f"SQL gerado pelo LLM: {sql_gerado_capturado['query']}")
        print(f"Resultado gabarito: {resultado_gabarito}")
        print(f"Resultado LLM: {resultado_llm}")

        assert resultado_llm == resultado_gabarito