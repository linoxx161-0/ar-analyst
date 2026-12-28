import asyncio

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.verificador_alucinacao import verificar_alucinacao


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=60)

    contexto = "Clientes inadimplentes há mais de 90 dias devem ser encaminhados para cobrança judicial."

    # Resposta com alucinação de propósito: inventa uma multa que não está no contexto
    resposta_com_alucinacao = (
        "Clientes inadimplentes há mais de 90 dias vão para cobrança judicial "
        "e pagam uma multa de 10% sobre o valor em atraso."
    )

    verificacao = await verificar_alucinacao(llm, contexto, resposta_com_alucinacao)

    print(f"Tem alucinação: {verificacao.tem_alucinacao}")
    print(f"Trechos não fundamentados: {verificacao.trechos_nao_fundamentados}")
    print(f"Justificativa: {verificacao.justificativa}")


if __name__ == "__main__":
    asyncio.run(main())