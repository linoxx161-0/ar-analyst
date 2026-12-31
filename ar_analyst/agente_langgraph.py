"""O mesmo agente do 4.2, agora orquestrado com LangGraph."""

import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from ar_analyst.agente import SYSTEM_PROMPT_AGENTE
from ar_analyst.agente import buscar_politica as _buscar_politica
from ar_analyst.config import Settings
from ar_analyst.sql_tool import executar_sql as _executar_sql


@tool
def executar_sql(query: str) -> str:
    """Executa uma consulta SQL SELECT (com LIMIT) no banco de clientes e faturas."""
    return json.dumps(_executar_sql(query), ensure_ascii=False, default=str)


@tool
def buscar_politica(consulta: str) -> str:
    """Busca trechos relevantes da política de cobrança da empresa."""
    return json.dumps(_buscar_politica(consulta), ensure_ascii=False)


FERRAMENTAS = [executar_sql, buscar_politica]


def criar_agente(settings: Settings):
    llm = ChatOpenAI(
        model=settings.model,
        base_url=settings.base_url,
        api_key=settings.api_key,
        timeout=120,
    ).bind_tools(FERRAMENTAS)

    def no_llm(state: MessagesState) -> dict:
        mensagens = [SystemMessage(SYSTEM_PROMPT_AGENTE)] + state["messages"]
        return {"messages": [llm.invoke(mensagens)]}

    grafo = StateGraph(MessagesState)
    grafo.add_node("llm", no_llm)
    grafo.add_node("tools", ToolNode(FERRAMENTAS))

    grafo.add_edge(START, "llm")
    grafo.add_conditional_edges("llm", tools_condition)  # vai para "tools" ou termina
    grafo.add_edge("tools", "llm")                       # depois da ferramenta, volta ao LLM

    return grafo.compile()


def perguntar(agente, pergunta: str, max_passos: int = 6):
    # Cada volta usa 2 nós (llm + tools), então o limite do grafo é o dobro dos passos
    return agente.invoke(
        {"messages": [HumanMessage(pergunta)]},
        config={"recursion_limit": max_passos * 2},
    )