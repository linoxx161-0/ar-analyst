import asyncio

from ar_analyst.config import load_settings
from openai import AsyncOpenAI


async def main() -> None:
    settings = load_settings()
    client = AsyncOpenAI(base_url=settings.base_url, api_key=settings.api_key)

    textos = [
        "fatura vencida há 90 dias",
        "conta em atraso há três meses",
        "receita de bolo de chocolate",
    ]

    resposta = await client.embeddings.create(
        model="gemini-embedding-001",  # modelo de embeddings do Gemini
        input=textos,
    )

    for texto, item in zip(textos, resposta.data):
        vetor = item.embedding
        print(f"'{texto}' -> vetor com {len(vetor)} dimensões, primeiros valores: {vetor[:5]}")


if __name__ == "__main__":
    asyncio.run(main())