# AR Analyst

Projeto de estudo de AI Engineering: API em FastAPI que responde perguntas sobre contas a receber usando LLM, SQL (DuckDB) e RAG.

## Stack
Python 3.12, uv, FastAPI, Pydantic, DuckDB, Chroma. SDK da OpenAI apontando para Gemini (principal) e Ollama (reserva).

## Regras
- Dados reais da JEM não entram no repositório nem vão para o LLM. Usar só data/ar_analyst.duckdb, gerado por generate_data.py.
- Chaves só no .env, que nunca é commitado.
- Estrutura: código e CLAUDE.md na raiz; data/, docs/, images/, _archive/.
