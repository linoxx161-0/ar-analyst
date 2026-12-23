import re

from rank_bm25 import BM25Okapi

from week2_chunking_demo import DOCUMENTO, dividir_em_chunks


def tokenizar(texto: str) -> list[str]:
    # Captura "500,00" como um token só, e separa o resto em palavras —
    # sem deixar vírgula/ponto grudados nas palavras
    return re.findall(r"\d+,\d+|\w+", texto.lower())


chunks = dividir_em_chunks(DOCUMENTO)
textos = [c["texto"] for c in chunks]

textos_tokenizados = [tokenizar(texto) for texto in textos]
bm25 = BM25Okapi(textos_tokenizados)

pergunta = "500,00"
pergunta_tokenizada = tokenizar(pergunta)

scores = bm25.get_scores(pergunta_tokenizada)

print(f"Pergunta: {pergunta}\n")
for i, (texto, score) in enumerate(zip(textos, scores)):
    print(f"[Chunk {i+1}, score={score:.2f}] {texto.strip()[:60]}...")