from uuid import uuid4

from app.detectors.pan_detector import find_pan_candidates
from app.schemas.scan import ScanResponse


def process_scan(text: str) -> ScanResponse:
    pan_matches = find_pan_candidates(text)
    detection_count = len(pan_matches)
    detected_types = ["PAN"] if detection_count > 0 else []

    # Never send the user's text or PAN back
    return ScanResponse(
        request_id=str(uuid4()),
        status="received",
        original_length=len(text),
        detected_types=detected_types,
        detection_count=detection_count,
        message="Input validated and accepted for scanning.",
    )
