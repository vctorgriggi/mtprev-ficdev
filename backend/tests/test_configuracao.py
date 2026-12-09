import pytest

from plataforma.config import Configuracao


def test_variavel_vazia_vale_como_ausente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("MODELO_AGENTE", "")
    cfg = Configuracao(_env_file=None)
    assert cfg.openai_api_key is None
    assert cfg.modelo_agente == "gpt-6-luna"
