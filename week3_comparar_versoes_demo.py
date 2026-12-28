import asyncio

import chromadb

from ar_analyst.config import load_settings
from ar_analyst.embeddings import OllamaEmbeddingFunction
from ar_analyst.llm import LLMClient
from ar_analyst.prompts import SYSTEM_PROMPT_RAG
from ar_analyst.prompts_v2 import SYSTEM_PROMPT_RAG_V2
from tests.golden_dataset import GOLDEN_DATASET


async def responder_com_prompt(pergunta: str, system_prompt: str, llm: LLMClient) -> str:
    cliente_chroma = chromadb.PersistentClient(path="data/chroma")
    colecao = cliente_chroma.get_collection("politicas", embedding_function=OllamaEmbeddingFunction())
    resultado = colecao.query(query_texts=[pergunta], n_results=2)
    contexto = "\n---\n".join(resultado["documents"][0])

    pergunta_final = f"{system_prompt}\n\nContexto:\n{contexto}\n\nPergunta: {pergunta}"
    resposta = await llm.ask(pergunta_final)
    return resposta.text


async def avaliar_versao(nome: str, system_prompt: str, llm: LLMClient) -> float:
    acertos = 0
    total = 0

    for item in GOLDEN_DATASET:
        if item["resposta_esperada_contem"] is None:
            continue

        total += 1
        resposta = await responder_com_prompt(item["pergunta"], system_prompt, llm)
        acertou = all(termo.lower() in resposta.lower() for termo in item["resposta_esperada_contem"])
        print(f"  Pergunta: {item['pergunta']}")
        print(f"  Esperava: {item['resposta_esperada_contem']}")
        print(f"  Resposta: {resposta}")
        print(f"  Acertou: {acertou}\n")
        if acertou:
            acertos += 1

    taxa = acertos / total if total else 0
    print(f"[{nome}] {acertos}/{total} acertos ({taxa:.0%})")
    return taxa


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=60)

    taxa_v1 = await avaliar_versao("Versão 1 (original)", SYSTEM_PROMPT_RAG, llm)
    taxa_v2 = await avaliar_versao("Versão 2 (reforçada)", SYSTEM_PROMPT_RAG_V2, llm)

    print(f"\nDiferença: {(taxa_v2 - taxa_v1):+.0%}")


if __name__ == "__main__":
    asyncio.run(main())