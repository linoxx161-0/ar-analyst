import chromadb

from ar_analyst.embeddings import OllamaEmbeddingFunction
from week2_chunking_demo import DOCUMENTO, dividir_em_chunks

cliente = chromadb.PersistentClient(path="data/chroma")
colecao = cliente.get_or_create_collection(
    "politicas",
    embedding_function=OllamaEmbeddingFunction(),
)

chunks = dividir_em_chunks(DOCUMENTO)

colecao.add(
    documents=[c["texto"] for c in chunks],
    metadatas=[c["metadata"] for c in chunks],
    ids=[f"chunk_{c['metadata']['chunk_numero']}" for c in chunks],
)

pergunta = "o que fazer com cliente que não paga há muito tempo?"
resultado = colecao.query(query_texts=[pergunta], n_results=2)

print(f"Pergunta: {pergunta}\n")
for texto, metadata, distancia in zip(
    resultado["documents"][0], resultado["metadatas"][0], resultado["distances"][0]
):
    print(f"[Chunk {metadata['chunk_numero']}, distância={distancia:.4f}]")
    print(texto.strip())
    print("---")