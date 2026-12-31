# AR Analyst

Assistente de contas a receber com IA. Você faz uma pergunta em português ("quais clientes devem mais e o que a política manda fazer com eles?") e um agente busca os dados no banco, consulta a política de cobrança e responde com números conferíveis e a fonte de cada regra.

Projeto de estudo de **AI Engineering**, construído em 4 semanas: aplicação com LLM, RAG, avaliação (evals) e agentes em produção.

- **API publicada:** https://ar-analyst.onrender.com/docs
  (plano grátis do Render: depois de 15 minutos parado, a primeira requisição demora cerca de 1 minuto para acordar o serviço)
- **Dados 100% sintéticos**, gerados por `generate_data.py`. Nenhum dado real de empresa entra no repositório ou vai para o LLM.

---

## Exemplo

**Pergunta**

```json
{ "pergunta": "Quais são os 3 clientes com maior valor de faturas vencidas? Segundo a política de cobrança, o que deve ser feito com eles?" }
```

**Resposta (resumida)**

```json
{
  "resposta": "1. Novais - Total vencido: R$ 684.388,11 ... Mais de 90 dias: R$ 533.833,01 (78%) ... De acordo com a política: clientes inadimplentes há mais de 90 dias devem ser encaminhados para cobrança judicial ...",
  "motivo_parada": "resposta_final",
  "passos": 2,
  "tokens": 3636,
  "dados": {
    "aging": {
      "data_referencia": "15/12/2026",
      "clientes": [
        { "nome": "Novais", "total_vencido": "R$ 684.388,11", "ate_30_dias": "R$ 32.634,27",
          "de_31_a_90_dias": "R$ 117.920,83", "mais_de_90_dias": "R$ 533.833,01",
          "percentual_mais_de_90_dias": "78%" }
      ]
    }
  }
}
```

- `resposta`: o texto escrito pelo modelo.
- `dados`: os números exatos, vindos direto do banco, **sem passar pelo modelo**. Mesmo que o texto resuma ou omita algo, os valores estão aqui.
- `motivo_parada`: por que o agente parou (`resposta_final`, `limite_passos`, `limite_tokens` ou `erros_seguidos`).

---

## Arquitetura

```mermaid
flowchart LR
    U[Usuário] -->|POST /perguntar| API[FastAPI<br/>api.py]
    API --> AG[Agente<br/>agente.py<br/>loop com limites]
    AG <-->|SDK da OpenAI| LLM[(LLM<br/>Gemini ou Ollama)]
    AG --> T1[aging_por_cliente<br/>SQL fixo e testado]
    AG --> T2[executar_sql<br/>SQL gerado pelo LLM<br/>com validação]
    AG --> T3[buscar_politica<br/>busca vetorial]
    T1 --> DB[(DuckDB<br/>clientes e faturas)]
    T2 --> DB
    T3 --> CH[(Chroma<br/>política de cobrança)]
    AG -.traces.-> LF[Langfuse]
    MCP[mcp_server.py] --> T2
    MCP --> T3
```

**Como uma pergunta é respondida**

1. A API recebe a pergunta e decide, por palavras-chave, quais ferramentas são **obrigatórias** (por exemplo, `buscar_politica` quando a pergunta fala de política).
2. O agente entra num loop: o LLM decide qual ferramenta chamar, o código executa, o resultado volta para o LLM, e assim por diante.
3. O loop para quando o LLM responde sem pedir ferramenta, ou quando um freio é acionado (passos, tokens ou erros seguidos).
4. Cada passo vira um trace no Langfuse: tokens de cada chamada ao LLM, entrada e saída de cada ferramenta, e erros destacados.

**As três ferramentas**

| Ferramenta | O que faz | Por que existe |
|---|---|---|
| `aging_por_cliente` | Maiores devedores com o valor de cada faixa de atraso (até 30, 31 a 90, mais de 90 dias), já formatado em reais | Cálculo crítico e frequente: SQL escrito e testado à mão, em vez de gerado pelo modelo |
| `executar_sql` | Executa um SELECT gerado pelo LLM | Perguntas abertas sobre os dados |
| `buscar_politica` | Busca vetorial nos trechos da política de cobrança | Regras de negócio que estão em texto, não em tabela |

---

## Stack

Python 3.12 · uv · FastAPI · Pydantic · DuckDB · Chroma · SDK da OpenAI (apontando para Gemini ou Ollama) · LangGraph · MCP · Langfuse · sqlglot · pytest · Promptfoo · Docker · Render

---

## Estrutura

```
ar_analyst/
  api.py                    API HTTP (FastAPI)
  agente.py                 agente: loop manual, limites, ferramentas, traces
  agente_langgraph.py       o mesmo agente orquestrado com LangGraph (estudo)
  llm.py                    cliente do LLM (ask, ask_structured, ask_with_tools)
  config.py                 leitura e validação das variáveis de ambiente
  sql_tool.py               execução de SQL com 4 camadas de validação
  camada_semantica.py       descrição do banco e das regras para o LLM
  politica.py               texto da política, divisão por parágrafo, índice no Chroma
  embeddings.py             embeddings configuráveis (Ollama ou Gemini)
  juiz.py                   LLM-as-a-Judge
  verificador_alucinacao.py detecção de afirmações sem base no contexto
  metricas.py               latência e custo por chamada
mcp_server.py               servidor MCP com as ferramentas de consulta
generate_data.py            gera o banco sintético (mesma seed = mesmos dados)
tests/                      testes e datasets de avaliação
weekN_*.py                  scripts de estudo de cada semana
Dockerfile, .dockerignore   imagem da API
```

---

## Como rodar no seu computador

**Pré-requisitos:** [uv](https://docs.astral.sh/uv/) e [Ollama](https://ollama.com) com dois modelos baixados:

```bash
ollama pull qwen2.5:7b   # modelo de chat (o que se saiu melhor com ferramentas)
ollama pull bge-m3       # modelo de embeddings
```

**Passos:**

```bash
uv sync                                  # instala as dependências
uv run python generate_data.py           # gera data/ar_analyst.duckdb
cp .env.example .env                     # e preencha as variáveis (ver abaixo)
uv run uvicorn ar_analyst.api:app --reload
```

Abra http://127.0.0.1:8000/docs e teste o `/perguntar`. Na primeira pergunta, o índice da política é criado no Chroma.

## Com Docker

```bash
docker build -t ar-analyst .
docker run --rm -p 8000:8000 --env-file .env \
  -e LLM_BASE_URL=http://host.docker.internal:11434/v1 \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434/v1 \
  ar-analyst
```

O banco sintético é gerado **durante o build**, dentro da imagem. O `.env` nunca entra na imagem: as chaves são passadas na hora de rodar. `host.docker.internal` é como o container enxerga o Ollama rodando na sua máquina.

## Deploy (Render, plano grátis)

O Render constrói a imagem a partir do `Dockerfile` e informa a porta pela variável `PORT`. No painel, cadastre as variáveis de ambiente apontando o chat e os embeddings para o Gemini (o Ollama não existe no servidor):

```
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-3.8-flash
EMBEDDING_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
EMBEDDING_MODEL=gemini-embedding-001
```

mais `LLM_API_KEY`, `EMBEDDING_API_KEY` e as três `LANGFUSE_*`.

---

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `LLM_BASE_URL` | sim | Endereço compatível com a API da OpenAI (Ollama ou Gemini) |
| `LLM_API_KEY` | sim | Chave do provedor (no Ollama, qualquer texto) |
| `LLM_MODEL` | sim | Modelo de chat, por exemplo `qwen2.5:7b` ou `gemini-3.8-flash` |
| `LANGFUSE_PUBLIC_KEY` | sim | Chave pública do Langfuse |
| `LANGFUSE_SECRET_KEY` | sim | Chave secreta do Langfuse |
| `LANGFUSE_HOST` | sim | Por exemplo `https://cloud.langfuse.com` |
| `OLLAMA_BASE_URL` | não | Endereço do Ollama para embeddings (padrão `http://localhost:11434/v1`) |
| `EMBEDDING_BASE_URL` | não | Outro provedor de embeddings (tem prioridade sobre `OLLAMA_BASE_URL`) |
| `EMBEDDING_MODEL` | não | Modelo de embeddings (padrão `bge-m3`) |
| `EMBEDDING_API_KEY` | não | Chave do provedor de embeddings |

Sem aspas nos valores: o Docker não remove aspas do `--env-file`.

---

## API

| Rota | Método | Descrição |
|---|---|---|
| `/perguntar` | POST | Recebe `{"pergunta": "..."}` e devolve `resposta`, `motivo_parada`, `passos`, `tokens` e `dados` |
| `/health` | GET | Verificação de que o serviço está no ar: `{"status": "ok"}` |
| `/docs` | GET | Documentação interativa (Swagger) |

Erros do provedor de LLM (limite de uso, indisponibilidade) viram **502** com uma mensagem clara.

## Servidor MCP

As ferramentas de consulta também estão disponíveis para qualquer cliente MCP (Claude Desktop, por exemplo):

```bash
uv run mcp dev mcp_server.py   # abre o MCP Inspector para testar
```

Ferramentas: `consultar_sql` e `buscar_politica`. Recurso: `schema://ar_analyst` (a camada semântica). O SQL passa pela mesma validação da API: um cliente MCP não consegue rodar `DELETE`.

---

## Testes e avaliação

```bash
uv run pytest -v
```

| Tipo | Arquivos | Precisa de LLM? |
|---|---|---|
| Determinísticos | `test_config`, `test_llm`, `test_tools`, `test_sql_validacao`, `test_aging` | Não |
| Retrieval (a busca traz o trecho certo?) | `test_retrieval` | Embeddings |
| Execution accuracy (o SQL gerado chega ao mesmo resultado do gabarito?) | `test_execution_accuracy` | Sim |

Avaliação das respostas do LLM:

- **Promptfoo** (`promptfooconfig.yaml`): roda o golden dataset contra o sistema. No Windows, aponte para o Python do projeto antes:
  `$env:PROMPTFOO_PYTHON = ".venv\Scripts\python.exe"` e depois `npx promptfoo@latest eval --max-concurrency 1`.
- **Suíte completa** (`week3_suite_avaliacao.py`): 12 cenários (política, consultas, fora de escopo, segurança), com LLM-as-a-Judge e relatório em JSON.

---

## Segurança

- **SQL gerado pelo LLM** passa por 4 camadas antes de executar: só `SELECT` (verificado com sqlglot), allowlist de tabelas, `LIMIT` obrigatório e conexão somente leitura.
- **Prompt injection** testado com tentativas de extrair a chave da API, trocar a persona e forçar respostas (`week3_prompt_injection_demo.py`).
- **Chaves** só no `.env` (fora do Git e da imagem Docker) e nas variáveis de ambiente do Render.
- **Dados sintéticos**, então podem ir para um provedor externo de LLM sem risco.

---

## Decisões e aprendizados

O que mais funcionou foi tirar do modelo aquilo que precisa estar sempre certo.

- **Ferramenta dedicada para cálculo crítico.** Pedir ao modelo para escrever o SQL de aging falhou de cinco formas diferentes em cinco execuções: clientes inventados, faixas inventadas, valores mil vezes menores (confusão entre `684388.11` e `R$ 684.388,11`). Uma ferramenta com o SQL fixo e os valores já formatados resolveu de vez.
- **Números fora do LLM.** O campo `dados` traz o resultado da ferramenta direto, sem passar pelo modelo. O LLM escreve o texto; o código cuida dos números.
- **Regras críticas no código, não só no prompt.** Ferramentas obrigatórias e limites de execução são garantidos pelo loop do agente. Instruções no prompt foram ignoradas várias vezes por modelos pequenos.
- **Chunking importa.** Por semanas, as respostas diziam "cobrança" em vez de "cobrança judicial". A causa não era o modelo: o corte em 40 tokens partia a frase ao meio, e a palavra "judicial" ficava num trecho que a busca não trazia. Dividir por parágrafo resolveu.
- **Um juiz fraco invalida a avaliação.** Com LLM-as-a-Judge rodando num modelo de 8B, a suíte reprovou respostas corretas e às vezes inventou críticas. A avaliação só é confiável com um juiz mais forte que o sistema avaliado.
- **Modelo e custo.** `qwen2.5:7b` usou ferramentas melhor que `llama3.1:8b`, mas com até 3 vezes mais tokens por pergunta. Dar contexto pronto (política inteira e aging calculado) reduziu de 7.302 para 3.636 tokens.

## Limitações conhecidas

- O roteador que decide as ferramentas obrigatórias usa palavras-chave; perguntas escritas de outro jeito podem não acioná-lo.
- A data de referência do dataset é fixa (15/12/2026), para os cálculos de atraso não mudarem com o tempo.
- O plano grátis do Gemini responde com limite de uso (429) ou indisponibilidade (503) com frequência; nesses casos a API devolve 502.
- O plano grátis do Render tem 512 MB de RAM, dorme sem uso, e não guarda arquivos entre reinícios (por isso o banco é gerado na imagem e o índice da política é recriado ao iniciar).
- A versão em LangGraph (`agente_langgraph.py`) é de estudo; a API usa o agente com loop manual, que tem os freios e as ferramentas obrigatórias.

---

## Roteiro do estudo

| Semana | Tema | Principais entregas |
|---|---|---|
| 1 | LLM Application Engineering | Cliente do LLM, structured outputs, function calling, FastAPI, logs, Langfuse, pytest |
| 2 | Context Engineering e RAG | Embeddings, chunking, Chroma, BM25, camada semântica, SQL gerado com validação, citações e recusa |
| 3 | Evals e Reliability | Golden datasets, Promptfoo, retrieval eval, execution accuracy, LLM-as-a-Judge, alucinação, prompt injection, custo e latência |
| 4 | Agentes e produção | Loop de agente à mão e com LangGraph, limites e falhas, MCP, traces, Docker, deploy |
