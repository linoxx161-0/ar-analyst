"""Função de embeddings configurável.

Padrão: Ollama local (bge-m3). Para usar outro provedor compatível com a API da
OpenAI (por exemplo, Gemini no deploy), defina EMBEDDING_BASE_URL,
EMBEDDING_MODEL e EMBEDDING_API_KEY.
"""

import os

from chromadb import Documents, EmbeddingFunction, Embeddings
from openai import OpenAI


def config_embeddings() -> tuple[str, str, str]:
    base_url = os.getenv("EMBEDDING_BASE_URL") or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    modelo = os.getenv("EMBEDDING_MODEL", "bge-m3")
    api_key = os.getenv("EMBEDDING_API_KEY", "ollama")
    return base_url, modelo, api_key


# O nome ficou do tempo em que só existia o Ollama; hoje serve para qualquer provedor.
class OllamaEmbeddingFunction(EmbeddingFunction):
    def __call__(self, input: Documents) -> Embeddings:
        base_url, modelo, api_key = config_embeddings()
        client = OpenAI(base_url=base_url, api_key=api_key)
        resposta = client.embeddings.create(model=modelo, input=input)
        return [item.embedding for item in resposta.data]
