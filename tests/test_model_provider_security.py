import asyncio

import pytest

from agent.config import settings
from agent.model_provider import (
    ModelNotConfigured,
    generate_completion,
    model_is_configured,
)


def configure(monkeypatch, provider="ollama", url="http://127.0.0.1:11434"):
    monkeypatch.setattr(settings, "llm_provider", provider)
    monkeypatch.setattr(settings, "llm_base_url", url)
    monkeypatch.setattr(settings, "llm_model", "llama3.2:3b")
    monkeypatch.setattr(settings, "llm_temperature", 0.3)
    monkeypatch.setattr(settings, "llm_timeout_seconds", 10.0)


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1:11434",
        "http://localhost:11434",
        "http://example.com:11434",
        "http://192.168.1.20:11434",
        "http://127.0.0.1:11434/path",
        "http://127.0.0.1:11434/?redirect=1",
        "http://user:password@127.0.0.1:11434",
    ],
)
def test_model_provider_rejects_unsafe_ollama_urls(monkeypatch, url):
    configure(monkeypatch, url=url)
    assert model_is_configured() is False


def test_model_provider_accepts_numeric_loopback(monkeypatch):
    configure(monkeypatch, url="http://127.0.0.1:11434")
    assert model_is_configured() is True


def test_model_provider_accepts_ipv6_loopback(monkeypatch):
    configure(monkeypatch, url="http://[::1]:11434")
    assert model_is_configured() is True


def test_external_provider_is_disabled(monkeypatch):
    configure(
        monkeypatch,
        provider="openai_compatible",
        url="https://api.openai.com/v1",
    )

    assert model_is_configured() is False

    with pytest.raises(ModelNotConfigured):
        asyncio.run(generate_completion([{"role": "user", "content": "test"}]))


def test_unsafe_url_is_rejected_before_network_access(monkeypatch):
    configure(monkeypatch, url="https://example.com")

    def forbidden_client(*args, **kwargs):
        raise AssertionError("Network client must not be created for an unsafe URL.")

    monkeypatch.setattr("agent.model_provider.httpx.AsyncClient", forbidden_client)

    with pytest.raises(ModelNotConfigured):
        asyncio.run(generate_completion([{"role": "user", "content": "test"}]))


def test_local_request_disables_environment_proxies(monkeypatch):
    configure(monkeypatch)

    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"message": {"content": "Local response"}}

    class FakeClient:
        def __init__(self, **kwargs):
            captured["client_options"] = kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, **kwargs):
            captured["url"] = url
            return FakeResponse()

    monkeypatch.setattr("agent.model_provider.httpx.AsyncClient", FakeClient)

    result = asyncio.run(
        generate_completion([{"role": "user", "content": "test"}])
    )

    assert result == "Local response"
    assert captured["url"] == "http://127.0.0.1:11434/api/chat"
    assert captured["client_options"]["trust_env"] is False
    assert captured["client_options"]["follow_redirects"] is False
