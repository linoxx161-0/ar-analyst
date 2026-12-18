"""Cliente do LLM: a única parte do projeto que conversa com o modelo."""

from dataclasses import dataclass

from openai import AsyncOpenAI

from ar_analyst.config import Settings

SYSTEM_PROMPT = "Responda em português do Brasil, de forma curta."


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
    """Guarda a conexão com o provedor e oferece um método: ask()."""

    def __init__(self, settings: Settings, timeout: float = 30, max_retries: int = 1):
        self.model = settings.model
        self._client = AsyncOpenAI(
            base_url=settings.base_url,
            api_key=settings.api_key,
            timeout=timeout,
            max_retries=max_retries,
        )

    async def ask(self, question: str) -> Answer:
        """Envia uma pergunta e devolve um Answer. É async: enquanto espera
        a resposta pela rede, o Python pode cuidar de outras perguntas."""
        resposta = await self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
        )
        return Answer(
            text=resposta.choices[0].message.content or "",
            input_tokens=resposta.usage.prompt_tokens,
            output_tokens=resposta.usage.completion_tokens,
        )
