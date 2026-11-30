import json
from pathlib import Path

import pytest
import requests

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def isolate_openweather(settings, monkeypatch):
    """Nenhum teste usa a chave real nem faz requisições HTTP."""
    settings.OPENWEATHER_API_KEY = "chave-falsa"

    def block_request(*args, **kwargs):
        # Não é capturado pelo "except requests.RequestException" do cliente.
        pytest.fail("O teste tentou fazer uma requisição HTTP real.")

    # requests.get e as demais funções do requests passam por este método.
    monkeypatch.setattr(requests.Session, "request", block_request)


@pytest.fixture
def payload():
    """Resposta real da OpenWeather para Florianópolis."""
    content = (FIXTURES / "openweather_florianopolis.json").read_text(encoding="utf-8")
    return json.loads(content)
