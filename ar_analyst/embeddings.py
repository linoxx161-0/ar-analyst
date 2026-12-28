"""Função de embeddings usando o Ollama local (modelo bge-m3)."""

from chromadb import EmbeddingFunction, Documents, Embeddings
from openai import OpenAI


class OllamaEmbeddingFunction(EmbeddingFunction):
    def __call__(self, input: Documents) -> Embeddings:
        client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
        resposta = client.embeddings.create(model="bge-m3", input=input)
        return [item.embedding for item in resposta.data]