"""Medição de latência e custo estimado por chamada ao LLM."""

import time
from dataclasses import dataclass

# Preços aproximados do Gemini free tier (por 1 milhão de tokens) - ajuste conforme o modelo real usado
CUSTO_POR_MILHAO_INPUT = 0.075   # USD, valor de referência
CUSTO_POR_MILHAO_OUTPUT = 0.30   # USD, valor de referência


@dataclass
class Metrica:
    pergunta: str
    latencia_segundos: float
    input_tokens: int
    output_tokens: int

    @property
    def custo_estimado_usd(self) -> float:
        custo_input = (self.input_tokens / 1_000_000) * CUSTO_POR_MILHAO_INPUT
        custo_output = (self.output_tokens / 1_000_000) * CUSTO_POR_MILHAO_OUTPUT
        return custo_input + custo_output


class Cronometro:
    def __enter__(self):
        self._inicio = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.duracao = time.perf_counter() - self._inicio