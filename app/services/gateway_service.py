from collections.abc import Callable

from app.config.domain_profiles import DEFAULT_DOMAIN, get_domain_profile
from app.providers.groq_provider import (
    ProviderAuthError,
    ProviderConfigError,
    ProviderServerError,
    ProviderTimeoutError,
    generate_groq_response,
)
from app.safety.output_validator import MaskValidationError
from app.schemas.gateway import GatewayMessage, GatewayResponse
from app.services.audit_service import record_audit_event
from app.services.scan_service import process_scan

PROVIDER_NAME = "groq"


def _error_category_for(exc: Exception) -> str:
    if isinstance(exc, MaskValidationError):
        return "safety_validation_error"
    if isinstance(exc, ProviderConfigError):
        return "provider_config_error"
    if isinstance(exc, ProviderAuthError):
        return "provider_auth_error"
    if isinstance(exc, ProviderTimeoutError):
        return "provider_timeout"
    if isinstance(exc, ProviderServerError):
        return "provider_server_error"
    return "gateway_error"


def process_gateway(
    messages: list[GatewayMessage],
    domain: str = DEFAULT_DOMAIN,
    provider_fn: Callable[[list[GatewayMessage]], str] | None = None,
) -> GatewayResponse:
    profile = get_domain_profile(domain)
    masked_messages: list[GatewayMessage] = []
    request_detection_count = 0
    response_detection_count = 0

    try:
        for msg in messages:
            scan_result = process_scan(msg.content, domain=profile.name)
            request_detection_count += scan_result.detection_count
            masked_messages.append(
                GatewayMessage(role=msg.role, content=scan_result.masked_text)
            )

        # Only validated masked_messages are ever passed to the external provider
        active_provider = provider_fn or generate_groq_response
        raw_ai_response = active_provider(masked_messages)

        if raw_ai_response and raw_ai_response.strip():
            response_scan = process_scan(raw_ai_response, domain=profile.name)
            sanitized_response = response_scan.masked_text
            response_detection_count = response_scan.detection_count
        else:
            sanitized_response = raw_ai_response
    except (
        MaskValidationError,
        ProviderConfigError,
        ProviderAuthError,
        ProviderTimeoutError,
        ProviderServerError,
    ) as exc:
        record_audit_event(
            domain=profile.name,
            provider=PROVIDER_NAME,
            detection_count=request_detection_count,
            response_detection_count=response_detection_count,
            request_status="failed",
            error_category=_error_category_for(exc),
        )
        raise

    record_audit_event(
        domain=profile.name,
        provider=PROVIDER_NAME,
        detection_count=request_detection_count,
        response_detection_count=response_detection_count,
        request_status="success",
        error_category=None,
    )

    return GatewayResponse(
        status="completed",
        domain=profile.name,
        masked_messages=masked_messages,
        total_detections=request_detection_count,
        request_detection_count=request_detection_count,
        response_detection_count=response_detection_count,
        provider_status="connected",
        ai_response=sanitized_response,
    )
