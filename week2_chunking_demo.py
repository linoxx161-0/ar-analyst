import tiktoken

encoding = tiktoken.get_encoding("cl100k_base")

DOCUMENTO = """
Política de cobrança da empresa.

Clientes com faturas vencidas há até 30 dias recebem um lembrete automático por e-mail,
sem qualquer ação de cobrança formal. Essa é a fase de cortesia.

Clientes com faturas vencidas entre 31 e 90 dias entram na fase de cobrança extrajudicial,
com ligações e e-mails do time financeiro, podendo haver suspensão temporária de novos pedidos.

Clientes inadimplentes há mais de 90 dias devem ser encaminhados para cobrança judicial,
exceto quando o valor em aberto for inferior a R$ 500,00, caso em que a cobrança
extrajudicial deve ser mantida por mais 60 dias antes do encaminhamento judicial.
""".strip()


def dividir_em_chunks(texto: str, tamanho_max_tokens: int = 40, sobreposicao: int = 10) -> list[dict]:
    tokens = encoding.encode(texto)
    chunks = []
    inicio = 0
    numero = 1

    while inicio < len(tokens):
        fim = inicio + tamanho_max_tokens
        pedaco_tokens = tokens[inicio:fim]
        pedaco_texto = encoding.decode(pedaco_tokens)

        chunks.append({
            "texto": pedaco_texto,
            "metadata": {
                "arquivo": "politica_cobranca.txt",
                "chunk_numero": numero,
                "tokens": len(pedaco_tokens),
            },
        })

        inicio += tamanho_max_tokens - sobreposicao
        numero += 1

    return chunks


if __name__ == "__main__":
    chunks = dividir_em_chunks(DOCUMENTO)
    for chunk in chunks:
        print(f"[Chunk {chunk['metadata']['chunk_numero']} - {chunk['metadata']['tokens']} tokens]")
        print(chunk["texto"].strip())
        print("---")