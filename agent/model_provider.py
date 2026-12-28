"""Backend-only OpenAI-compatible chat-completions adapter.

No provider credentials are exposed to the dashboard or CREW WORLD client.
"""
from typing import Any
import httpx
from agent.config import settings


class ModelNotConfigured(RuntimeError):
    """Raised when no supported model provider has been configured."""


class ModelProviderError(RuntimeError):
    """Raised when the configured provider cannot complete a request."""


def model_is_configured() -> bool:
    return (
        settings.llm_provider == "openai_compatible"
        and bool(settings.llm_api_key.strip())
        and bool(settings.llm_model.strip())
    )


async def generate_completion(messages: list[dict[str, str]]) -> str:
    if settings.llm_provider != "openai_compatible":
        raise ModelNotConfigured("Unsupported LLM_PROVIDER. The current adapter supports openai_compatible.")
    if not model_is_configured():
        raise ModelNotConfigured(
            "AI model is not configured. Set LLM_API_KEY and LLM_MODEL in the local .env file."
        )

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    payload: dict[str, Any] = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": settings.llm_temperature,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ModelProviderError("The model provider returned an empty response.")
        return content.strip()
    except ModelProviderError:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelProviderError(f"Model provider request failed: {exc}") from exc
