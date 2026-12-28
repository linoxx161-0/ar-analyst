import asyncio

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from week2_rag_completo_demo import responder_com_rag


def call_api(prompt, options, context):
    settings = load_settings()
    llm = LLMClient(settings, timeout=60)
    resposta = asyncio.run(responder_com_rag(prompt, llm))
    return {"output": resposta}