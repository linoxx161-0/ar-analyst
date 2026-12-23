import tiktoken

# cl100k_base é o encoding usado pelos modelos GPT-4/GPT-3.5 (aproximação boa o suficiente para estimar)
encoding = tiktoken.get_encoding("cl100k_base")


def contar_tokens(texto: str) -> int:
    return len(encoding.encode(texto))


if __name__ == "__main__":
    textos = [
        "o que é aging de recebíveis?",
        "Clientes inadimplentes há mais de 90 dias devem ser encaminhados para cobrança judicial, "
        "exceto quando o valor em aberto for inferior a R$ 500,00, caso em que a cobrança "
        "extrajudicial deve ser mantida por mais 60 dias antes do encaminhamento.",
    ]

    for texto in textos:
        qtd = contar_tokens(texto)
        print(f"{qtd} tokens: {texto[:50]}...")