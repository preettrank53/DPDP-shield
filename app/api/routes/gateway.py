from fastapi import APIRouter, HTTPException

from app.safety.output_validator import MaskValidationError
from app.schemas.gateway import GatewayRequest, GatewayResponse
from app.services.gateway_service import process_gateway

router = APIRouter(prefix="/v1", tags=["gateway"])


@router.post("/gateway", response_model=GatewayResponse)
def gateway_endpoint(payload: GatewayRequest) -> GatewayResponse:
    try:
        return process_gateway(payload.messages, domain=payload.domain)
    except MaskValidationError as exc:
        # Fail closed; never leak original conversation content
        raise HTTPException(
            status_code=500,
            detail="Unable to safely process gateway request.",
        ) from exc
