from uuid import uuid4

from app.detectors.aadhaar_detector import find_aadhaar_candidates
from app.detectors.bank_account_detector import find_bank_account_candidates
from app.detectors.pan_detector import find_pan_candidates
from app.detectors.phone_detector import find_phone_candidates
from app.detectors.upi_detector import find_upi_candidates
from app.schemas.scan import ScanResponse


def process_scan(text: str) -> ScanResponse:
    bank_matches = find_bank_account_candidates(text)
    bank_spans = {(m["start"], m["end"]) for m in bank_matches}

    # Prefer context-backed BANK_ACCOUNT over bare AADHAAR on the same digits
    aadhaar_matches = [
        m for m in find_aadhaar_candidates(text) if (m["start"], m["end"]) not in bank_spans
    ]

    detector_results = [
        ("PAN", find_pan_candidates(text)),
        ("AADHAAR", aadhaar_matches),
        ("PHONE", find_phone_candidates(text)),
        ("UPI", find_upi_candidates(text)),
        ("BANK_ACCOUNT", bank_matches),
    ]

    detected_types = [label for label, matches in detector_results if matches]
    detection_count = sum(len(matches) for _, matches in detector_results)

    # Never send the user's text or detected values back
    return ScanResponse(
        request_id=str(uuid4()),
        status="received",
        original_length=len(text),
        detected_types=detected_types,
        detection_count=detection_count,
        message="Input validated and accepted for scanning.",
    )
