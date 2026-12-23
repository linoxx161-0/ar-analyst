import asyncio

from ar_analyst.camada_semantica import CAMADA_SEMANTICA
from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.sql_tool import TOOLS_SCHEMA_SQL, FUNCOES_SQL


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=90, max_retries=2)

    pergunta = (
        f"{CAMADA_SEMANTICA}\n\n"
        "Com base no schema acima, responda: quantos clientes do segmento "
        "'Tecnologia' têm faturas inadimplentes?"
    )

    resposta = await llm.ask_with_tools(pergunta, tools=TOOLS_SCHEMA_SQL, funcoes=FUNCOES_SQL)

    print(resposta.text)
    print(f"\nTotal de tokens: {resposta.total_tokens}")


if __name__ == "__main__":
    asyncio.run(main())