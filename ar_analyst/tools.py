"""Funções que o LLM pode pedir para executar (Function Calling).
Cada função aqui consulta o banco de dados de verdade — read-only."""

import duckdb

DB_PATH = "data/ar_analyst.duckdb"


def consultar_total_em_aberto(cliente: str) -> dict:
    """Consulta o total em aberto (faturas vencidas ou a vencer) de um cliente."""
    con = duckdb.connect(DB_PATH, read_only=True)
    resultado = con.sql(
        """
        SELECT c.nome, SUM(f.valor) AS total_em_aberto, COUNT(*) AS qtd_faturas
        FROM faturas f
        JOIN clientes c ON c.cliente_id = f.cliente_id
        WHERE c.nome ILIKE ?
          AND f.status IN ('vencida', 'a_vencer')
        GROUP BY c.nome
        """,
        params=[f"%{cliente}%"],
    ).fetchall()
    con.close()

    if not resultado:
        return {"encontrado": False, "mensagem": f"Nenhum dado em aberto para '{cliente}'"}

    nome, total, qtd = resultado[0]
    return {
        "encontrado": True,
        "cliente": nome,
        "total_em_aberto": float(total),
        "quantidade_faturas": qtd,
    }

# Schema que descreve a função para o LLM (formato exigido pela API)
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "consultar_total_em_aberto",
            "description": "Consulta o total em aberto (faturas vencidas ou a vencer) de um cliente pelo nome",
            "parameters": {
                "type": "object",
                "properties": {
                    "cliente": {"type": "string", "description": "Nome (ou parte do nome) do cliente"}
                },
                "required": ["cliente"],
            },
        },
    }
]

# Mapa de nome -> função real, para executar depois que o LLM decidir
FUNCOES_DISPONIVEIS = {
    "consultar_total_em_aberto": consultar_total_em_aberto,
}