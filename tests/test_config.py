import pytest

from ar_analyst.config import load_settings


def test_load_settings_falha_sem_chave(monkeypatch):
    """Se LLM_API_KEY não existir, load_settings() deve levantar erro."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setattr("ar_analyst.config.load_dotenv", lambda *args, **kwargs: None)
    with pytest.raises(RuntimeError):
        load_settings()