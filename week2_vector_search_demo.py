import chromadb
from chromadb import EmbeddingFunction, Documents, Embeddings
from openai import OpenAI

from ar_analyst.config import load_settings
from week2_chunking_demo import DOCUMENTO, dividir_em_chunks

settings = load_settings()
_client_gemini = OpenAI(base_url=settings.base_url, api_key=settings.api_key)


class GeminiEmbeddingFunction(EmbeddingFunction):
    def __call__(self, input: Documents) -> Embeddings:
        resposta = _client_gemini.embeddings.create(
            model="gemini-embedding-001",
            input=input,
        )
        return [item.embedding for item in resposta.data]


cliente = chromadb.PersistentClient(path="data/chroma")
colecao = cliente.get_or_create_collection(
    "politicas",
    embedding_function=GeminiEmbeddingFunction(),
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