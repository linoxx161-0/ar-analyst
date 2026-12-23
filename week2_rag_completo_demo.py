import asyncio

import chromadb

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.prompts import SYSTEM_PROMPT_RAG
from week2_vector_search_demo import GeminiEmbeddingFunction


async def responder_com_rag(pergunta: str, llm: LLMClient) -> str:
    cliente_chroma = chromadb.PersistentClient(path="data/chroma")
    colecao = cliente_chroma.get_collection("politicas", embedding_function=GeminiEmbeddingFunction())

    resultado = colecao.query(query_texts=[pergunta], n_results=2)
    chunks_encontrados = resultado["documents"][0]
    distancias = resultado["distances"][0]

    # Filtro simples: só considera "evidência" se a distância for razoável
    LIMITE_DISTANCIA = 0.6
    contexto_relevante = [
        chunk for chunk, dist in zip(chunks_encontrados, distancias) if dist < LIMITE_DISTANCIA
    ]

    if not contexto_relevante:
        return "Não encontrei informação relevante sobre isso nos dados disponíveis."

    contexto = "\n---\n".join(contexto_relevante)
    pergunta_final = (
        f"{SYSTEM_PROMPT_RAG}\n\nContexto (política de cobrança):\n{contexto}\n\nPergunta: {pergunta}"
    )

    resposta = await llm.ask(pergunta_final)
    return resposta.text


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=60)

    perguntas = [
        "o que fazer com cliente que não paga há muito tempo?",  # tem evidência
        "qual a capital da França?",  # sem evidência nos documentos
    ]

    for pergunta in perguntas:
        print(f"Pergunta: {pergunta}")
        resposta = await responder_com_rag(pergunta, llm)
        print(f"Resposta: {resposta}\n")


if __name__ == "__main__":
    asyncio.run(main())