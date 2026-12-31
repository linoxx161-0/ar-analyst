FROM python:3.12-slim

# uv: o mesmo gerenciador de pacotes que você usa no Windows
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app

# 1) Primeiro só as dependências. Essa etapa fica em cache:
#    só é refeita quando o pyproject.toml ou o uv.lock mudam.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# 2) Depois o código da aplicação (muda com frequência, então vem por último)
COPY ar_analyst/ ./ar_analyst/
COPY generate_data.py ./

# 3) O banco sintético é gerado aqui, na construção da imagem.
#    Mesma seed = mesmos dados, então dá o mesmo banco do seu computador.
RUN mkdir -p data && /app/.venv/bin/python generate_data.py

# O Render informa a porta pela variável PORT; localmente, usa 8000.
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "/app/.venv/bin/uvicorn ar_analyst.api:app --host 0.0.0.0 --port ${PORT}"]
