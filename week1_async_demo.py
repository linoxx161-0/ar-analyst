"""Semana 1, tópico 1: mesmas 3 perguntas, uma de cada vez vs. todas ao mesmo tempo.

Uso:
    uv run python week1_async_demo.py
"""

import asyncio
import time

from ar_analyst.config import load_settings
from ar_analyst.llm import Answer, LLMClient

PERGUNTAS = [
    "O que é aging de contas a receber?",
    "O que é DSO (Days Sales Outstanding)?",
    "O que é inadimplência?",
]


async def sequencial(llm: LLMClient) -> list[Answer]:
    """Uma pergunta por vez: só manda a próxima quando a anterior voltar."""
    respostas = []
    for pergunta in PERGUNTAS:
        respostas.append(await llm.ask(pergunta))
    return respostas


async def concorrente(llm: LLMClient) -> list[Answer]:
    """Manda as três de uma vez e espera todas voltarem."""
    return await asyncio.gather(*(llm.ask(p) for p in PERGUNTAS))


async def main() -> None:
    llm = LLMClient(load_settings())

    for nome, estrategia in [("sequencial", sequencial), ("concorrente", concorrente)]:
        inicio = time.perf_counter()
        respostas = await estrategia(llm)
        segundos = time.perf_counter() - inicio
        tokens = sum(r.input_tokens + r.output_tokens for r in respostas)
        print(f"{nome:<12} {segundos:5.1f} s   {tokens} tokens")

    print("\nÚltima rodada de respostas:")
    for pergunta, resposta in zip(PERGUNTAS, respostas):
        print(f"\n> {pergunta}\n{resposta.text}")


if __name__ == "__main__":
    asyncio.run(main())
