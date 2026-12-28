import os

from google import genai
from google.genai import errors, types

from app.schemas.gateway import GatewayMessage

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_TIMEOUT_MS = 15000


class ProviderConfigError(Exception):
    pass


class ProviderAuthError(Exception):
    pass


class ProviderTimeoutError(Exception):
    pass


class ProviderServerError(Exception):
    pass


def _build_contents(
    masked_messages: list[GatewayMessage],
) -> tuple[str | None, list[types.Content]]:
    system_parts: list[str] = []
    contents: list[types.Content] = []

    for msg in masked_messages:
        if msg.role == "system":
            system_parts.append(msg.content)
        else:
            role = "model" if msg.role == "assistant" else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.content)],
                )
            )

    system_instruction = "\n".join(system_parts) if system_parts else None
    return system_instruction, contents


def generate_gemini_response(
    masked_messages: list[GatewayMessage],
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ProviderConfigError("AI provider API key is not configured.")

    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    system_instruction, contents = _build_contents(masked_messages)
    if not contents:
        raise ProviderServerError("No user or assistant messages to forward.")

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )
        config = (
            types.GenerateContentConfig(system_instruction=system_instruction)
            if system_instruction
            else None
        )
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=config,
        )
        text = getattr(response, "text", None)
        if not text:
            raise ProviderServerError("AI provider returned an empty response.")
        return text
    except (ProviderConfigError, ProviderAuthError, ProviderTimeoutError, ProviderServerError):
        raise
    except TimeoutError as exc:
        raise ProviderTimeoutError("AI provider request timed out.") from exc
    except errors.ClientError as exc:
        code = getattr(exc, "code", None)
        if code in (401, 403):
            raise ProviderAuthError("AI provider authentication failed.") from exc
        if code in (408, 504):
            raise ProviderTimeoutError("AI provider request timed out.") from exc
        raise ProviderServerError("AI provider rejected the request.") from exc
    except (errors.ServerError, errors.APIError) as exc:
        raise ProviderServerError("AI provider is currently unavailable.") from exc
    except Exception as exc:
        if "timeout" in type(exc).__name__.lower() or "timed out" in str(exc).lower():
            raise ProviderTimeoutError("AI provider request timed out.") from exc
        raise ProviderServerError("AI provider request failed.") from exc
