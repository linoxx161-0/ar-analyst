"""Configuração do AR Analyst: lê o .env e devolve um objeto Settings."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# campo do Settings -> nome da variável no .env
VARIAVEIS = {
    "base_url": "LLM_BASE_URL",
    "api_key": "LLM_API_KEY",
    "model": "LLM_MODEL",
    "langfuse_public_key": "LANGFUSE_PUBLIC_KEY",
    "langfuse_secret_key": "LANGFUSE_SECRET_KEY",
    "langfuse_host": "LANGFUSE_HOST",
}


@dataclass(frozen=True)
class Settings:
    """As configurações do projeto. frozen=True: depois de criado, ninguém altera."""

    base_url: str
    api_key: str
    model: str
    langfuse_public_key: str
    langfuse_secret_key: str
    langfuse_host: str


def load_settings() -> Settings:
    """Carrega o .env e devolve um Settings. Levanta erro se faltar variável."""
    load_dotenv()
    faltando = [nome for nome in VARIAVEIS.values() if not os.getenv(nome)]
    if faltando:
        raise RuntimeError(f"Faltam variáveis no .env: {', '.join(faltando)}")
    return Settings(**{campo: os.environ[nome] for campo, nome in VARIAVEIS.items()})
