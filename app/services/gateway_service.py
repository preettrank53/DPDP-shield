from collections.abc import Callable

from app.config.domain_profiles import DEFAULT_DOMAIN, get_domain_profile
from app.providers.gemini_provider import generate_gemini_response
from app.schemas.gateway import GatewayMessage, GatewayResponse
from app.services.scan_service import process_scan


def process_gateway(
    messages: list[GatewayMessage],
    domain: str = DEFAULT_DOMAIN,
    provider_fn: Callable[[list[GatewayMessage]], str] | None = None,
) -> GatewayResponse:
    profile = get_domain_profile(domain)
    masked_messages: list[GatewayMessage] = []
    total_detections = 0

    for msg in messages:
        scan_result = process_scan(msg.content, domain=profile.name)
        total_detections += scan_result.detection_count
        masked_messages.append(
            GatewayMessage(role=msg.role, content=scan_result.masked_text)
        )

    # Only validated masked_messages are ever passed to the external provider
    active_provider = provider_fn or generate_gemini_response
    ai_response = active_provider(masked_messages)

    return GatewayResponse(
        status="completed",
        domain=profile.name,
        masked_messages=masked_messages,
        total_detections=total_detections,
        provider_status="connected",
        ai_response=ai_response,
    )
