"""Agente com loop de tool use escrito à mão, com limites de execução."""

import json
import logging
from dataclasses import dataclass, field

import chromadb
import duckdb

from ar_analyst.camada_semantica import CAMADA_SEMANTICA
from ar_analyst.embeddings import OllamaEmbeddingFunction
from ar_analyst.llm import LLMClient
from ar_analyst.politica import obter_colecao
from ar_analyst.sql_tool import DB_PATH, executar_sql
from langfuse import get_client, observe

logger = logging.getLogger(__name__)

langfuse = get_client()
MAX_PASSOS = 6
MAX_TOKENS = 20_000        # NOVO: orçamento de tokens por pergunta
MAX_ERROS_SEGUIDOS = 3     # NOVO: para depois de 3 falhas de ferramenta em sequência

SYSTEM_PROMPT_AGENTE = f"""
Você é o AR Analyst, assistente de contas a receber.
Use as ferramentas para buscar dados reais antes de responder. Nunca invente números, nomes ou valores.
Se uma ferramenta devolver "erro", leia a mensagem, corrija a chamada e tente de novo.
Só responda quando tiver os dados reais. Se não conseguir, diga que não conseguiu.
- executar_sql: para dados de clientes e faturas. Toda query DEVE ter LIMIT.
- buscar_politica: para regras da política de cobrança.
- aging_por_cliente: para os maiores devedores, com o valor de cada faixa de atraso.
  Use esta ferramenta em vez de escrever SQL de aging. Os valores já vêm em reais:
  copie-os exatamente como vierem, sem converter nem arredondar.
Quando tiver tudo o que precisa, responda em português, de forma curta, citando a fonte.
Se a pergunta for sobre o que fazer com clientes, você DEVE chamar buscar_politica antes de responder.

{CAMADA_SEMANTICA}
""".strip()


# NOVO: o resultado diz não só a resposta, mas por que o agente parou
@dataclass
class ResultadoAgente:
    resposta: str
    passos: int
    tokens: int
    motivo_parada: str  # "resposta_final", "limite_passos", "limite_tokens" ou "erros_seguidos"
    dados: dict = field(default_factory=dict)  # resultados das ferramentas, sem passar pelo modelo


def buscar_politica(consulta: str) -> dict:
    """Busca trechos da política de cobrança no Chroma."""
    colecao = obter_colecao()
    resultado = colecao.query(query_texts=[consulta], n_results=3)
    return {"trechos": resultado["documents"][0]}


DATA_REFERENCIA = "2026-12-15"


def _brl(valor) -> str:
    """Formata um número no padrão brasileiro: 684388.11 -> 'R$ 684.388,11'."""
    texto = f"{float(valor):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def aging_por_cliente(top_n: int = 3) -> dict:
    """Maiores devedores (faturas vencidas), com o valor de cada faixa de atraso.
    O SQL é fixo e testado: o modelo só escolhe quantos clientes quer."""
    top_n = max(1, min(int(top_n), 20))
    con = duckdb.connect(DB_PATH, read_only=True)
    try:
        linhas = con.sql(
            """
            WITH vencidas AS (
                SELECT c.cliente_id, c.nome, f.valor,
                       CAST(? AS DATE) - f.data_vencimento AS dias
                FROM faturas f
                JOIN clientes c ON c.cliente_id = f.cliente_id
                WHERE f.status = 'vencida'
            ),
            ranking AS (
                SELECT cliente_id, nome, SUM(valor) AS total
                FROM vencidas
                GROUP BY cliente_id, nome
                ORDER BY total DESC
                LIMIT ?
            )
            SELECT r.cliente_id, r.nome, r.total,
                   SUM(CASE WHEN v.dias <= 30 THEN v.valor ELSE 0 END) AS ate_30,
                   SUM(CASE WHEN v.dias BETWEEN 31 AND 90 THEN v.valor ELSE 0 END) AS de_31_a_90,
                   SUM(CASE WHEN v.dias > 90 THEN v.valor ELSE 0 END) AS mais_de_90
            FROM ranking r
            JOIN vencidas v ON v.cliente_id = r.cliente_id
            GROUP BY r.cliente_id, r.nome, r.total
            ORDER BY r.total DESC
            """,
            params=[DATA_REFERENCIA, top_n],
        ).fetchall()
    finally:
        con.close()

    clientes = []
    for cliente_id, nome, total, ate_30, de_31_a_90, mais_de_90 in linhas:
        clientes.append({
            "cliente_id": cliente_id,
            "nome": nome,
            "total_vencido": _brl(total),
            "ate_30_dias": _brl(ate_30),
            "de_31_a_90_dias": _brl(de_31_a_90),
            "mais_de_90_dias": _brl(mais_de_90),
            "percentual_mais_de_90_dias": f"{float(mais_de_90) / float(total):.0%}",
        })
    return {"data_referencia": "15/12/2026", "clientes": clientes}


FERRAMENTAS = {
    "executar_sql": executar_sql,
    "buscar_politica": buscar_politica,
    "aging_por_cliente": aging_por_cliente,
}

SCHEMA_FERRAMENTAS = [
    {
        "type": "function",
        "function": {
            "name": "executar_sql",
            "description": "Executa uma consulta SQL SELECT (com LIMIT) no banco de clientes e faturas.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_politica",
            "description": "Busca trechos relevantes da política de cobrança da empresa.",
            "parameters": {
                "type": "object",
                "properties": {"consulta": {"type": "string"}},
                "required": ["consulta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "aging_por_cliente",
            "description": "Lista os maiores devedores (faturas vencidas) com o valor de cada faixa de atraso, já formatado em reais.",
            "parameters": {
                "type": "object",
                "properties": {"top_n": {"type": "integer", "description": "Quantos clientes listar (padrão 3)"}},
                "required": [],
            },
        },
    },
]


# NOVO: executa uma ferramenta sem deixar nenhuma falha derrubar o loop
def _executar_ferramenta(nome: str, argumentos_json: str) -> dict:
    if nome not in FERRAMENTAS:
        return {"erro": f"Ferramenta desconhecida: {nome}"}
    try:
        argumentos = json.loads(argumentos_json)
    except json.JSONDecodeError:
        return {"erro": f"Argumentos inválidos (não são JSON): {argumentos_json}"}
    try:
        return FERRAMENTAS[nome](**argumentos)
    except Exception as e:
        return {"erro": f"Falha ao executar {nome}: {e}"}

@observe(name="ar-analyst-agente", as_type="agent")
async def rodar_agente(llm: LLMClient, pergunta: str, exigir: set[str] | None = None) -> ResultadoAgente:
    mensagens = [
        {"role": "system", "content": SYSTEM_PROMPT_AGENTE},
        {"role": "user", "content": pergunta},
    ]
    tokens_usados = 0
    erros_seguidos = 0
    ferramentas_usadas: set[str] = set()
    dados: dict = {}

    for passo in range(1, MAX_PASSOS + 1):
        with langfuse.start_as_current_observation(
            as_type="generation", name=f"llm-passo-{passo}", model=llm.model
        ) as geracao:
            resposta = await llm._client.chat.completions.create(
                model=llm.model,
                messages=mensagens,
                tools=SCHEMA_FERRAMENTAS,
            )
            mensagem = resposta.choices[0].message
            geracao.update(
                output=mensagem.content or [c.function.name for c in (mensagem.tool_calls or [])],
                usage_details={
                    "input": resposta.usage.prompt_tokens,
                    "output": resposta.usage.completion_tokens,
                } if resposta.usage else None,
            )
        if resposta.usage:
            tokens_usados += resposta.usage.total_tokens

        if not mensagem.tool_calls:
            faltando = (exigir or set()) - ferramentas_usadas
            if faltando:
                logger.info("Passo %d: resposta recusada, faltou chamar %s", passo, faltando)
                mensagens.append({"role": "assistant", "content": mensagem.content or ""})
                mensagens.append({"role": "user", "content": f"Antes de responder, chame a ferramenta: {', '.join(sorted(faltando))}."})
                continue
            logger.info("Passo %d: resposta final (%d tokens)", passo, tokens_usados)
            return ResultadoAgente(mensagem.content or "", passo, tokens_usados, "resposta_final", dados=dados)

        # NOVO: freio de tokens
        if tokens_usados > MAX_TOKENS:
            logger.warning("Passo %d: orçamento de tokens estourado (%d)", passo, tokens_usados)
            return ResultadoAgente(
                f"Parei: a pergunta passou do orçamento de {MAX_TOKENS} tokens ({tokens_usados}).",
                passo, tokens_usados, "limite_tokens", dados=dados,
            )

        mensagens.append(mensagem)
        for chamada in mensagem.tool_calls:
            nome = chamada.function.name
            ferramentas_usadas.add(nome)
            logger.info("Passo %d: chamando %s(%s)", passo, nome, chamada.function.arguments)
            with langfuse.start_as_current_observation(as_type="tool", name=nome) as obs_ferramenta:
                resultado = _executar_ferramenta(nome, chamada.function.arguments)
                obs_ferramenta.update(
                    input=chamada.function.arguments,
                    output=resultado,
                    level="ERROR" if "erro" in resultado else "DEFAULT",
                )
            if nome == "aging_por_cliente" and "erro" not in resultado:
                dados["aging"] = resultado
            # NOVO: conta erros em sequência (um sucesso zera a contagem)
            erros_seguidos = erros_seguidos + 1 if "erro" in resultado else 0

            mensagens.append({
                "role": "tool",
                "tool_call_id": chamada.id,
                "content": json.dumps(resultado, ensure_ascii=False, default=str),
            })

        # NOVO: freio de erros seguidos
        if erros_seguidos >= MAX_ERROS_SEGUIDOS:
            logger.warning("Passo %d: %d erros seguidos, parando", passo, erros_seguidos)
            return ResultadoAgente(
                f"Parei: as ferramentas falharam {erros_seguidos} vezes seguidas. Não vou responder sem dados reais.",
                passo, tokens_usados, "erros_seguidos", dados=dados,
            )

    return ResultadoAgente(
        f"Parei após {MAX_PASSOS} passos sem chegar a uma resposta final.",
        MAX_PASSOS, tokens_usados, "limite_passos", dados=dados,
    )