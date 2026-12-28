import asyncio

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.juiz import avaliar_resposta


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=60)

    avaliacao = await avaliar_resposta(
        llm,
        pergunta="o que fazer com cliente que não paga há muito tempo?",
        resposta="Esse cliente deve ser processado judicialmente para cobrança.",
        criterio="Deve mencionar que clientes inadimplentes há mais de 90 dias vão para cobrança judicial",
    )

    print(f"Aprovado: {avaliacao.aprovado}")
    print(f"Nota: {avaliacao.nota}/5")
    print(f"Justificativa: {avaliacao.justificativa}")


if __name__ == "__main__":
    asyncio.run(main())