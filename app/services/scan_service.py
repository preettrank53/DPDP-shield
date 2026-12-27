from uuid import uuid4

from app.detectors.aadhaar_detector import find_aadhaar_candidates
from app.detectors.bank_account_detector import find_bank_account_candidates
from app.detectors.pan_detector import find_pan_candidates
from app.detectors.phone_detector import find_phone_candidates
from app.detectors.upi_detector import find_upi_candidates
from app.masking.masker import mask_text
from app.safety.output_validator import MaskValidationError, validate_masked_output
from app.schemas.scan import ScanResponse


def _has_overlap(candidate: dict[str, int | str], higher_priority: list[dict[str, int | str]]) -> bool:
    c_start = int(candidate["start"])
    c_end = int(candidate["end"])
    return any(
        c_start < int(other["end"]) and int(other["start"]) < c_end
        for other in higher_priority
    )


def process_scan(text: str) -> ScanResponse:
    pan_matches = find_pan_candidates(text)
    upi_matches = find_upi_candidates(text)
    bank_matches = find_bank_account_candidates(text)

    # Prefer context-backed BANK_ACCOUNT, full UPI IDs, and 91-prefixed PHONE over bare AADHAAR
    phone_matches = [
        m
        for m in find_phone_candidates(text)
        if not _has_overlap(m, bank_matches + upi_matches)
    ]
    aadhaar_matches = [
        m
        for m in find_aadhaar_candidates(text)
        if not _has_overlap(m, bank_matches + phone_matches)
    ]

    detector_results = [
        ("PAN", pan_matches),
        ("AADHAAR", aadhaar_matches),
        ("PHONE", phone_matches),
        ("UPI", upi_matches),
        ("BANK_ACCOUNT", bank_matches),
    ]

    all_detections = [match for _, matches in detector_results for match in matches]

    try:
        masked_text = mask_text(text, all_detections)
        validate_masked_output(text, all_detections, masked_text)
    except (ValueError, MaskValidationError) as exc:
        raise MaskValidationError("Masking safety check failed") from exc

    detected_types = [label for label, matches in detector_results if matches]
    detection_count = len(all_detections)

    # Never send the user's text or detected values back
    return ScanResponse(
        request_id=str(uuid4()),
        status="received",
        original_length=len(text),
        detected_types=detected_types,
        detection_count=detection_count,
        masked_text=masked_text,
        message="Input validated and accepted for scanning.",
    )


def prepare_ai_input(scan_result: ScanResponse) -> str:
    # Extract only validated masked_text so callers cannot pass raw user text directly
    return scan_result.masked_text
