"""Entregável da semana 0: chama o LLM e mostra a resposta e os tokens usados.

Uso:
    uv run python hello_llm.py
    uv run python hello_llm.py "Explique o que é aging de contas a receber"
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

VARIAVEIS = ["LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"]


def carregar_config() -> dict[str, str]:
    """Lê as variáveis do .env e para com uma mensagem clara se faltar alguma."""
    load_dotenv()  # copia o conteúdo do .env para as variáveis de ambiente
    faltando = [nome for nome in VARIAVEIS if not os.getenv(nome)]
    if faltando:
        sys.exit(f"Faltam variáveis no .env: {', '.join(faltando)}")
    return {nome: os.getenv(nome) for nome in VARIAVEIS}


def main() -> None:
    config = carregar_config()

    # O SDK é da OpenAI, mas o base_url aponta para o Gemini.
    # Trocar de provedor (ex.: Ollama) é só mudar o .env, não o código.
    client = OpenAI(base_url=config["LLM_BASE_URL"], api_key=config["LLM_API_KEY"])

    pergunta = sys.argv[1] if len(sys.argv) > 1 else "Em uma frase: o que é um LLM?"

    resposta = client.chat.completions.create(
        model=config["LLM_MODEL"],
        messages=[
            {"role": "system", "content": "Responda em português do Brasil, de forma curta."},
            {"role": "user", "content": pergunta},
        ],
    )

    print(f"Modelo:   {config['LLM_MODEL']}")
    print(f"Pergunta: {pergunta}\n")
    print(resposta.choices[0].message.content)

    uso = resposta.usage
    print(f"\nTokens -> entrada: {uso.prompt_tokens} | saída: {uso.completion_tokens} | total: {uso.total_tokens}")


if __name__ == "__main__":
    main()
