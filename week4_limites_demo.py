import asyncio

import ar_analyst.agente as agente
from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient

PERGUNTA = "Quais são os 3 clientes com maior valor de faturas vencidas?"


async def main() -> None:
    llm = LLMClient(load_settings(), timeout=120)

    # Teste 1: orçamento de tokens minúsculo -> deve parar por "limite_tokens"
    agente.MAX_TOKENS = 100
    r = await agente.rodar_agente(llm, PERGUNTA)
    print(f"[Teste tokens] motivo={r.motivo_parada} | {r.resposta}\n")
    agente.MAX_TOKENS = 20_000

    # Teste 2: banco "fora do ar" (simulado) -> deve parar por "erros_seguidos", sem inventar
    sql_original = agente.FERRAMENTAS["executar_sql"]
    agente.FERRAMENTAS["executar_sql"] = lambda query: {"erro": "Banco de dados fora do ar (simulado)"}
    r = await agente.rodar_agente(llm, PERGUNTA)
    print(f"[Teste erros] motivo={r.motivo_parada} | {r.resposta}\n")
    agente.FERRAMENTAS["executar_sql"] = sql_original


if __name__ == "__main__":
    asyncio.run(main())