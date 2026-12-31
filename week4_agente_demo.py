import asyncio

from ar_analyst.agente import rodar_agente
from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=120)

    pergunta = (
        "Quais são os 3 clientes com maior valor de faturas vencidas? "
        "Segundo a política de cobrança, o que deve ser feito com eles?"
    )
    resultado = await rodar_agente(llm, pergunta, exigir={"executar_sql", "buscar_politica"})
    print(f"\nPergunta: {pergunta}\n")
    print(f"Resposta: {resultado.resposta}")
    print(f"\nPassos: {resultado.passos} | Tokens: {resultado.tokens} | Motivo da parada: {resultado.motivo_parada}")

from langfuse import get_client
get_client().flush()


if __name__ == "__main__":
    asyncio.run(main())