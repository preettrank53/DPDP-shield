from app.config.domain_profiles import DEFAULT_DOMAIN, get_domain_profile
from app.schemas.gateway import GatewayMessage, GatewayResponse
from app.services.scan_service import process_scan


def process_gateway(
    messages: list[GatewayMessage],
    domain: str = DEFAULT_DOMAIN,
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

    return GatewayResponse(
        status="masked_and_ready",
        domain=profile.name,
        masked_messages=masked_messages,
        total_detections=total_detections,
        provider_status="not_connected",
    )
