"""API HTTP do AR Analyst: recebe uma pergunta e responde usando o agente."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from openai import APIError
from pydantic import BaseModel

from ar_analyst.agente import rodar_agente
from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.politica import obter_colecao

logger = logging.getLogger(__name__)



@asynccontextmanager
async def lifespan(app: FastAPI):
    # Cria o índice da política na primeira vez. Se o provedor de embeddings
    # falhar agora, a API sobe mesmo assim e tenta de novo na primeira pergunta.
    try:
        obter_colecao()
    except Exception as e:
        logger.warning("Índice da política não criado no início: %s", e)
    yield


app = FastAPI(title="AR Analyst API", lifespan=lifespan)
llm = LLMClient(load_settings(), timeout=120)


class PerguntaRequest(BaseModel):
    pergunta: str


class RespostaResponse(BaseModel):
    resposta: str
    motivo_parada: str
    passos: int
    tokens: int
    dados: dict = {}


@app.post("/perguntar", response_model=RespostaResponse)
async def perguntar(req: PerguntaRequest):
    try:
        texto = req.pergunta.lower()
        exigir = set()
        if any(p in texto for p in ("polític", "o que fazer", "deve ser feito")):
            exigir.add("buscar_politica")
        if "vencid" in texto and any(p in texto for p in ("maior", "maiores")):
            exigir.add("aging_por_cliente")
        resultado = await rodar_agente(llm, req.pergunta, exigir=exigir or None)
    except APIError as e:
        logger.error("Falha ao falar com o modelo: %s", e)
        raise HTTPException(status_code=502, detail="O modelo de linguagem não respondeu. Tente novamente.")

    return RespostaResponse(
        resposta=resultado.resposta,
        motivo_parada=resultado.motivo_parada,
        passos=resultado.passos,
        tokens=resultado.tokens,
        dados=resultado.dados,
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
