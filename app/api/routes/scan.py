from fastapi import APIRouter

from app.schemas.scan import ScanRequest, ScanResponse
from app.services.scan_service import process_scan

router = APIRouter(prefix="/v1", tags=["scan"])


@router.post("/scan", response_model=ScanResponse)
def scan_text(payload: ScanRequest) -> ScanResponse:
    return process_scan(payload.text)
