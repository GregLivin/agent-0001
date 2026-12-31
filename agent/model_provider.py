"""Local-only Ollama model provider adapter."""
import ipaddress
from typing import Any
from urllib.parse import urlsplit

import httpx

from agent.config import settings


class ModelNotConfigured(RuntimeError):
    """Raised when the local model provider is not safely configured."""


class ModelProviderError(RuntimeError):
    """Raised when the local model provider cannot complete a request."""


def _validated_ollama_base_url() -> str | None:
    """Accept only plain HTTP URLs using a numeric loopback IP address."""
    raw_url = settings.llm_base_url.strip()

    try:
        parts = urlsplit(raw_url)
        host = parts.hostname
        address = ipaddress.ip_address(host) if host else None
        _ = parts.port
    except ValueError:
        return None

    if parts.scheme != "http":
        return None

    if address is None or not address.is_loopback:
        return None

    if parts.username or parts.password:
        return None

    if parts.path not in ("", "/") or parts.query or parts.fragment:
        return None

    return raw_url.rstrip("/")


def model_is_configured() -> bool:
    """Report ready only when a local Ollama endpoint and model are configured."""
    return (
        settings.llm_provider == "ollama"
        and bool(settings.llm_model.strip())
        and _validated_ollama_base_url() is not None
    )


async def generate_completion(messages: list[dict[str, str]]) -> str:
    """Generate a completion using local Ollama only."""
    if settings.llm_provider != "ollama":
        raise ModelNotConfigured(
            "Only the local Ollama provider is permitted. External providers are disabled."
        )

    base_url = _validated_ollama_base_url()

    if not settings.llm_model.strip() or base_url is None:
        raise ModelNotConfigured(
            "Local Ollama is not safely configured. Check LLM_PROVIDER, LLM_MODEL, and LLM_BASE_URL."
        )

    url = f"{base_url}/api/chat"
    payload: dict[str, Any] = {
        "model": settings.llm_model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": settings.llm_temperature},
    }
    headers = {"Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(
            timeout=settings.llm_timeout_seconds,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        content = data["message"]["content"]

        if not isinstance(content, str) or not content.strip():
            raise ModelProviderError("The local model returned an empty response.")

        return content.strip()

    except ModelProviderError:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelProviderError(f"Local model request failed: {exc}") from exc
