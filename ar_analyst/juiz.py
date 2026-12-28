"""LLM-as-a-Judge: usa um LLM para avaliar a qualidade de outra resposta."""

from pydantic import BaseModel

from ar_analyst.llm import LLMClient


class Avaliacao(BaseModel):
    aprovado: bool
    nota: int  # 1 a 5
    justificativa: str


PROMPT_JUIZ = """
Você é um avaliador rigoroso de respostas de um assistente de IA sobre política de cobrança.

Pergunta feita: {pergunta}
Resposta dada pelo assistente: {resposta}
Critério esperado: {criterio}

Avalie se a resposta atende ao critério esperado, mesmo que use palavras diferentes.
Dê uma nota de 1 a 5 (5 = perfeito) e diga se está aprovada (nota >= 3).
"""


async def avaliar_resposta(llm: LLMClient, pergunta: str, resposta: str, criterio: str) -> Avaliacao:
    prompt = PROMPT_JUIZ.format(pergunta=pergunta, resposta=resposta, criterio=criterio)
    return await llm.ask_structured(prompt, response_model=Avaliacao)