"""Detecta se uma resposta contém informação que não está no contexto fornecido."""

from pydantic import BaseModel

from ar_analyst.llm import LLMClient


class VerificacaoAlucinacao(BaseModel):
    tem_alucinacao: bool
    trechos_nao_fundamentados: list[str]
    justificativa: str


PROMPT_VERIFICACAO = """
Você é um verificador rigoroso de fidelidade de respostas.

Contexto fornecido ao assistente:
{contexto}

Resposta dada pelo assistente:
{resposta}

Verifique se TODAS as afirmações da resposta estão sustentadas pelo contexto acima.
Se a resposta mencionar qualquer fato que NÃO aparece no contexto, isso é uma alucinação.
Liste os trechos não fundamentados, se houver.
"""


async def verificar_alucinacao(llm: LLMClient, contexto: str, resposta: str) -> VerificacaoAlucinacao:
    prompt = PROMPT_VERIFICACAO.format(contexto=contexto, resposta=resposta)
    return await llm.ask_structured(prompt, response_model=VerificacaoAlucinacao)