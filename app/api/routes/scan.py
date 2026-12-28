from fastapi import APIRouter, HTTPException

from app.safety.output_validator import MaskValidationError
from app.schemas.scan import ScanRequest, ScanResponse
from app.services.scan_service import process_scan

router = APIRouter(prefix="/v1", tags=["scan"])


@router.post("/scan", response_model=ScanResponse)
def scan_text(payload: ScanRequest) -> ScanResponse:
    try:
        return process_scan(payload.text, domain=payload.domain)
    except MaskValidationError as exc:
        # Fail closed with a generic error; never expose raw input or internal details
        raise HTTPException(status_code=500, detail="Unable to safely process request.") from exc
