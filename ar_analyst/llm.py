"""Cliente do LLM: a única parte do projeto que conversa com o modelo."""

from dotenv import load_dotenv
load_dotenv()  # carrega o .env ANTES de qualquer coisa que dependa dele

import json
import logging
from dataclasses import dataclass
from typing import TypeVar

from langfuse import observe, get_client
from openai import (
    AsyncOpenAI,
    AuthenticationError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
)
from pydantic import BaseModel

from ar_analyst.config import Settings

langfuse = get_client()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "Responda em português do Brasil, de forma curta."

T = TypeVar("T", bound=BaseModel)


@dataclass
class Answer:
    text: str
    input_tokens: int
    output_tokens: int

    @property
    def total_tokens(self) -> int:
        """Retorna o total de tokens (entrada + saída)."""
        return self.input_tokens + self.output_tokens


class LLMClient:
    """Guarda a conexão com o provedor e oferece três métodos:
    ask() para texto livre, ask_structured() para resposta validada,
    ask_with_tools() para deixar o LLM consultar dados reais."""

    def __init__(self, settings: Settings, timeout: float = 30, max_retries: int = 1):
        self.model = settings.model
        self._client = AsyncOpenAI(
            base_url=settings.base_url,
            api_key=settings.api_key,
            timeout=timeout,
            max_retries=max_retries,
        )
    @observe()
    async def ask(self, question: str) -> Answer:
        """Envia uma pergunta e devolve um Answer. É async: enquanto espera
        a resposta pela rede, o Python pode cuidar de outras perguntas."""
        logger.info("Enviando pergunta ao modelo %s", self.model)
        try:
            resposta = await self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": question},
                ],
            )
            logger.info("Resposta recebida: %d tokens", resposta.usage.total_tokens)
            return Answer(
                text=resposta.choices[0].message.content or "",
                input_tokens=resposta.usage.prompt_tokens,
                output_tokens=resposta.usage.completion_tokens,
            )
        except AuthenticationError:
            logger.error("Falha de autenticacao — chave invalida")
            raise RuntimeError("Chave da API inválida ou expirada. Confira o .env")
        except RateLimitError:
            logger.warning("Rate limit atingido no Gemini")
            raise RuntimeError("Limite de uso do Gemini atingido. Tente em alguns minutos ou use Ollama")
        except APITimeoutError:
            logger.warning("Timeout na chamada ao Gemini")
            raise RuntimeError("Gemini demorou demais para responder. Tente novamente")
        except APIConnectionError:
            logger.error("Falha de conexao com o Gemini")
            raise RuntimeError("Sem conexão com o Gemini. Verifique sua internet")
    @observe()
    async def ask_structured(self, question: str, response_model: type[T]) -> T:
        """Envia uma pergunta e devolve um objeto validado no formato de
        response_model, em vez de texto solto."""
        logger.info("Enviando pergunta estruturada ao modelo %s", self.model)
        try:
            resposta = await self._client.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": question},
                ],
                response_format=response_model,
            )
            logger.info("Resposta estruturada recebida")
            return resposta.choices[0].message.parsed
        except AuthenticationError:
            logger.error("Falha de autenticacao — chave invalida")
            raise RuntimeError("Chave da API inválida ou expirada. Confira o .env")
        except RateLimitError:
            logger.warning("Rate limit atingido no Gemini")
            raise RuntimeError("Limite de uso do Gemini atingido. Tente em alguns minutos ou use Ollama")
        except APITimeoutError:
            logger.warning("Timeout na chamada ao Gemini")
            raise RuntimeError("Gemini demorou demais para responder. Tente novamente")
        except APIConnectionError:
            logger.error("Falha de conexao com o Gemini")
            raise RuntimeError("Sem conexão com o Gemini. Verifique sua internet")
    @observe()
    async def ask_with_tools(self, question: str, tools: list[dict], funcoes: dict) -> Answer:
        """Pergunta ao LLM, deixando ele chamar funções reais quando precisar
        de dados que não sabe de cabeça (ex: consultar o banco)."""
        logger.info("Enviando pergunta com tools ao modelo %s", self.model)
        mensagens = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ]

        try:
            # 1a chamada: o LLM decide se quer chamar uma função
            resposta = await self._client.chat.completions.create(
                model=self.model,
                messages=mensagens,
                tools=tools,
            )
            mensagem = resposta.choices[0].message

            # Se o LLM NÃO pediu nenhuma função, a resposta já é final
            if not mensagem.tool_calls:
                logger.info("LLM respondeu direto, sem chamar nenhuma funcao")
                return Answer(
                    text=mensagem.content or "",
                    input_tokens=resposta.usage.prompt_tokens,
                    output_tokens=resposta.usage.completion_tokens,
                )

            # 2. O LLM pediu uma função — nós executamos de verdade
            mensagens.append(mensagem)  # guarda o pedido do LLM no histórico
            for chamada in mensagem.tool_calls:
                nome_funcao = chamada.function.name
                argumentos = json.loads(chamada.function.arguments)
                logger.info("LLM pediu a funcao %s com argumentos %s", nome_funcao, argumentos)
                resultado_real = funcoes[nome_funcao](**argumentos)  # RODA A FUNÇÃO DE VERDADE

                mensagens.append({
                    "role": "tool",
                    "tool_call_id": chamada.id,
                    "content": json.dumps(resultado_real, ensure_ascii=False),
                })

            # 3. Manda o resultado real de volta, pede a resposta final em texto
            resposta_final = await self._client.chat.completions.create(
                model=self.model,
                messages=mensagens,
            )
            logger.info("Resposta final recebida apos chamada de funcao")
            return Answer(
                text=resposta_final.choices[0].message.content or "",
                input_tokens=resposta.usage.prompt_tokens + resposta_final.usage.prompt_tokens,
                output_tokens=resposta.usage.completion_tokens + resposta_final.usage.completion_tokens,
            )
        except AuthenticationError:
            logger.error("Falha de autenticacao — chave invalida")
            raise RuntimeError("Chave da API inválida ou expirada. Confira o .env")
        except RateLimitError:
            logger.warning("Rate limit atingido no Gemini")
            raise RuntimeError("Limite de uso do Gemini atingido. Tente em alguns minutos ou use Ollama")
        except APITimeoutError:
            logger.warning("Timeout na chamada ao Gemini")
            raise RuntimeError("Gemini demorou demais para responder. Tente novamente")
        except APIConnectionError:
            logger.error("Falha de conexao com o Gemini")
            raise RuntimeError("Sem conexão com o Gemini. Verifique sua internet")