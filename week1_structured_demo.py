import asyncio

from pydantic import BaseModel

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient


class ResumoFatura(BaseModel):
    cliente: str
    total_em_aberto: float
    esta_vencida: bool


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings)

    resultado = await llm.ask_structured(
        "A empresa 'Comércio Silva' tem uma fatura de R$ 2.450,90 em aberto, "
        "vencida há 15 dias. Resuma isso.",
        response_model=ResumoFatura,
    )

    print(f"Cliente: {resultado.cliente}")
    print(f"Total em aberto: R$ {resultado.total_em_aberto}")
    print(f"Vencida: {resultado.esta_vencida}")
    print(f"\nTipo do objeto: {type(resultado)}")  # confirma que é ResumoFatura, não texto


if __name__ == "__main__":
    asyncio.run(main())