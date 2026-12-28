import chromadb

from ar_analyst.embeddings import OllamaEmbeddingFunction
from tests.retrieval_dataset import RETRIEVAL_DATASET


def test_retrieval_encontra_chunk_certo():
    cliente = chromadb.PersistentClient(path="data/chroma")
    colecao = cliente.get_collection("politicas", embedding_function=OllamaEmbeddingFunction())

    acertos = 0
    for item in RETRIEVAL_DATASET:
        resultado = colecao.query(query_texts=[item["pergunta"]], n_results=2)
        chunks_numeros_retornados = [m["chunk_numero"] for m in resultado["metadatas"][0]]

        if item["chunk_esperado"] in chunks_numeros_retornados:
            acertos += 1
        else:
            print(f"FALHOU: '{item['pergunta']}' esperava chunk {item['chunk_esperado']}, "
                  f"recebeu {chunks_numeros_retornados}")

    taxa_acerto = acertos / len(RETRIEVAL_DATASET)
    print(f"\nTaxa de acerto do retrieval: {taxa_acerto:.0%} ({acertos}/{len(RETRIEVAL_DATASET)})")

    assert taxa_acerto >= 0.6