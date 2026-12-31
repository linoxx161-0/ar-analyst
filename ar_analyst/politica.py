"""Política de cobrança: o texto, a divisão em trechos e o índice no Chroma.

Cada modelo de embeddings tem a sua coleção (os vetores de modelos diferentes
não são compatíveis). Se a coleção ainda não existir, ela é criada na hora.
"""

import re

import chromadb

from ar_analyst.embeddings import OllamaEmbeddingFunction, config_embeddings

CAMINHO_CHROMA = "data/chroma"

DOCUMENTO = """
Clientes com faturas vencidas há até 30 dias recebem um lembrete automático por e-mail,
sem qualquer ação de cobrança formal. Essa é a fase de cortesia.

Clientes com faturas vencidas entre 31 e 90 dias entram na fase de cobrança extrajudicial,
com ligações e e-mails do time financeiro, podendo haver suspensão temporária de novos pedidos.

Clientes inadimplentes há mais de 90 dias devem ser encaminhados para cobrança judicial,
exceto quando o valor em aberto for inferior a R$ 500,00, caso em que a cobrança
extrajudicial deve ser mantida por mais 60 dias antes do encaminhamento judicial.
""".strip()


def dividir_por_paragrafo(texto: str) -> list[str]:
    """Um trecho por parágrafo: nenhuma regra fica cortada ao meio."""
    paragrafos = [" ".join(p.split()) for p in texto.split("\n\n")]
    return [p for p in paragrafos if p]


def nome_colecao() -> str:
    _, modelo, _ = config_embeddings()
    return "politica_" + re.sub(r"[^a-zA-Z0-9_-]", "_", modelo)


def obter_colecao():
    cliente = chromadb.PersistentClient(path=CAMINHO_CHROMA)
    colecao = cliente.get_or_create_collection(nome_colecao(), embedding_function=OllamaEmbeddingFunction())
    if colecao.count() == 0:
        trechos = dividir_por_paragrafo(DOCUMENTO)
        colecao.add(
            documents=trechos,
            metadatas=[{"arquivo": "politica_cobranca.txt", "trecho": i} for i in range(1, len(trechos) + 1)],
            ids=[f"trecho_{i}" for i in range(1, len(trechos) + 1)],
        )
    return colecao
