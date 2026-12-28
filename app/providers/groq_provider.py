import os

import requests

from app.schemas.gateway import GatewayMessage

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
DEFAULT_TIMEOUT_SECONDS = 15.0


class ProviderConfigError(Exception):
    pass


class ProviderAuthError(Exception):
    pass


class ProviderTimeoutError(Exception):
    pass


class ProviderServerError(Exception):
    pass


def generate_groq_response(
    masked_messages: list[GatewayMessage],
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ProviderConfigError("AI provider API key is not configured.")

    model_name = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
    payload = {
        "model": model_name,
        "messages": [{"role": m.role, "content": m.content} for m in masked_messages],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            GROQ_API_URL,
            json=payload,
            headers=headers,
            timeout=timeout_seconds,
        )
    except requests.Timeout as exc:
        raise ProviderTimeoutError("AI provider request timed out.") from exc
    except requests.RequestException as exc:
        raise ProviderServerError("AI provider is currently unavailable.") from exc

    if response.status_code in (401, 403):
        raise ProviderAuthError("AI provider authentication failed.")
    if response.status_code in (408, 504):
        raise ProviderTimeoutError("AI provider request timed out.")
    if response.status_code >= 400:
        raise ProviderServerError("AI provider is currently unavailable.")

    try:
        data = response.json()
        text = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ProviderServerError("AI provider returned an invalid response.") from exc

    if not isinstance(text, str) or not text.strip():
        raise ProviderServerError("AI provider returned an empty response.")
    return text
