"""API HTTP do AR Analyst."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.tools import TOOLS_SCHEMA, FUNCOES_DISPONIVEIS

app = FastAPI(title="AR Analyst API")

settings = load_settings()
llm = LLMClient(settings)


class PerguntaRequest(BaseModel):
    pergunta: str


class RespostaResponse(BaseModel):
    resposta: str
    total_tokens: int


@app.post("/perguntar", response_model=RespostaResponse)
async def perguntar(req: PerguntaRequest):
    try:
        resultado = await llm.ask_with_tools(
            req.pergunta, tools=TOOLS_SCHEMA, funcoes=FUNCOES_DISPONIVEIS
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return RespostaResponse(resposta=resultado.text, total_tokens=resultado.total_tokens)


@app.get("/")
async def raiz():
    return {"status": "AR Analyst API no ar"}