from fastapi import APIRouter, Depends, HTTPException, Request

from app.providers.groq_provider import (
    ProviderAuthError,
    ProviderConfigError,
    ProviderServerError,
    ProviderTimeoutError,
)
from app.safety.output_validator import MaskValidationError
from app.schemas.gateway import GatewayRequest, GatewayResponse
from app.security.auth import verify_api_key
from app.security.rate_limiter import enforce_gateway_rate_limit
from app.services.audit_service import AuditLogError
from app.services.gateway_service import process_gateway

MAX_GATEWAY_BODY_BYTES = 65536

router = APIRouter(prefix="/v1", tags=["gateway"])


async def enforce_gateway_size_limit(request: Request) -> None:
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > MAX_GATEWAY_BODY_BYTES:
                raise HTTPException(status_code=413, detail="Request payload too large.")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid Content-Length header.") from exc

    body = await request.body()
    if len(body) > MAX_GATEWAY_BODY_BYTES:
        raise HTTPException(status_code=413, detail="Request payload too large.")


@router.post(
    "/gateway",
    response_model=GatewayResponse,
    dependencies=[
        Depends(verify_api_key),
        Depends(enforce_gateway_rate_limit),
        Depends(enforce_gateway_size_limit),
    ],
)
def gateway_endpoint(payload: GatewayRequest) -> GatewayResponse:
    try:
        return process_gateway(payload.messages, domain=payload.domain)
    except MaskValidationError as exc:
        # Fail closed; never leak original conversation content
        raise HTTPException(
            status_code=500,
            detail="Unable to safely process gateway request.",
        ) from exc
    except AuditLogError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to record audit event safely.",
        ) from exc
    except ProviderConfigError as exc:
        raise HTTPException(status_code=503, detail="AI provider is not configured.") from exc
    except ProviderAuthError as exc:
        raise HTTPException(status_code=502, detail="AI provider authentication failed.") from exc
    except ProviderTimeoutError as exc:
        raise HTTPException(status_code=504, detail="AI provider request timed out.") from exc
    except ProviderServerError as exc:
        raise HTTPException(status_code=502, detail="AI provider is currently unavailable.") from exc
