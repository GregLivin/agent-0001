"""Backend-only model provider adapter supporting local Ollama and OpenAI-compatible APIs."""
from typing import Any
import httpx
from agent.config import settings


class ModelNotConfigured(RuntimeError):
    """Raised when no supported model provider has been configured."""


class ModelProviderError(RuntimeError):
    """Raised when the configured provider cannot complete a request."""


def model_is_configured() -> bool:
    if settings.llm_provider == "ollama":
        return bool(settings.llm_model.strip())

    if settings.llm_provider == "openai_compatible":
        return bool(settings.llm_api_key.strip() and settings.llm_model.strip())

    return False


async def generate_completion(messages: list[dict[str, str]]) -> str:
    provider = settings.llm_provider

    if not model_is_configured():
        raise ModelNotConfigured("AI model is not configured. Check LLM_PROVIDER and LLM_MODEL in .env.")

    if provider == "ollama":
        url = f"{settings.llm_base_url.rstrip('/')}/api/chat"
        payload: dict[str, Any] = {
            "model": settings.llm_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": settings.llm_temperature},
        }
        headers = {"Content-Type": "application/json"}

    elif provider == "openai_compatible":
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": settings.llm_temperature,
        }
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }

    else:
        raise ModelNotConfigured(f"Unsupported LLM_PROVIDER: {provider}")

    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        if provider == "ollama":
            content = data["message"]["content"]
        else:
            content = data["choices"][0]["message"]["content"]

        if not isinstance(content, str) or not content.strip():
            raise ModelProviderError("The model provider returned an empty response.")

        return content.strip()

    except ModelProviderError:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelProviderError(f"Model provider request failed: {exc}") from exc
