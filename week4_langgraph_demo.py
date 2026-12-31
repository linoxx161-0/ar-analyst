from ar_analyst.agente_langgraph import criar_agente, perguntar
from ar_analyst.config import load_settings


def main() -> None:
    settings = load_settings()
    agente = criar_agente(settings)

    # Mostra o desenho do grafo (texto Mermaid)
    print(agente.get_graph().draw_mermaid())

    pergunta = (
        "Quais são os 3 clientes com maior valor de faturas vencidas? "
        "Segundo a política de cobrança, o que deve ser feito com eles?"
    )
    resultado = perguntar(agente, pergunta)

    print("\n--- Passo a passo ---")
    for msg in resultado["messages"]:
        if getattr(msg, "tool_calls", None):
            for chamada in msg.tool_calls:
                print(f"[llm pediu] {chamada['name']}({chamada['args']})")
        elif msg.type == "tool":
            print(f"[ferramenta respondeu] {msg.content[:120]}...")

    print(f"\n--- Resposta final ---\n{resultado['messages'][-1].content}")


if __name__ == "__main__":
    main()