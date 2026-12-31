"""Servidor MCP do AR Analyst: expõe as ferramentas de consulta para qualquer cliente MCP."""

import json

from mcp.server import MCPServer

from ar_analyst.agente import buscar_politica as _buscar_politica
from ar_analyst.camada_semantica import CAMADA_SEMANTICA
from ar_analyst.sql_tool import executar_sql as _executar_sql

mcp = MCPServer("AR Analyst")


@mcp.tool()
def consultar_sql(query: str) -> str:
    """Executa uma consulta SQL SELECT (com LIMIT) no banco de clientes e faturas.
    Leia o recurso schema://ar_analyst antes, para saber as tabelas e regras."""
    return json.dumps(_executar_sql(query), ensure_ascii=False, default=str)


@mcp.tool()
def buscar_politica(consulta: str) -> str:
    """Busca trechos relevantes da política de cobrança da empresa."""
    return json.dumps(_buscar_politica(consulta), ensure_ascii=False)


@mcp.resource("schema://ar_analyst")
def schema() -> str:
    """Descrição das tabelas, colunas e regras de negócio do banco."""
    return CAMADA_SEMANTICA