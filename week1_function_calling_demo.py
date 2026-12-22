import asyncio

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.tools import TOOLS_SCHEMA, FUNCOES_DISPONIVEIS


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings)

    pergunta = "Qual o total em aberto da empresa Sampaio Lima Ltda.?"
    resposta = await llm.ask_with_tools(pergunta, tools=TOOLS_SCHEMA, funcoes=FUNCOES_DISPONIVEIS)

    print(f"Pergunta: {pergunta}\n")
    print(resposta.text)
    print(f"\nTotal de tokens: {resposta.total_tokens}")


if __name__ == "__main__":
    asyncio.run(main())