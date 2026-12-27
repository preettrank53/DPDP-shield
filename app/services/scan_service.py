from uuid import uuid4

from app.detectors.aadhaar_detector import find_aadhaar_candidates_with_reasons
from app.detectors.bank_account_detector import find_bank_account_candidates_with_reasons
from app.detectors.pan_detector import find_pan_candidates
from app.detectors.phone_detector import find_phone_candidates
from app.detectors.upi_detector import find_upi_candidates
from app.masking.masker import mask_text
from app.safety.output_validator import MaskValidationError, validate_masked_output
from app.schemas.scan import DetectionExplanation, ScanResponse


def _has_overlap(candidate: dict[str, int | str], higher_priority: list[dict[str, int | str]]) -> bool:
    c_start = int(candidate["start"])
    c_end = int(candidate["end"])
    return any(
        c_start < int(other["end"]) and int(other["start"]) < c_end
        for other in higher_priority
    )


def _with_default_reason(
    matches: list[dict[str, int | str]],
    confidence: str,
    reason: str,
) -> list[dict[str, int | str]]:
    return [
        {**m, "confidence": confidence, "reason": reason}
        for m in matches
    ]


def process_scan(text: str) -> ScanResponse:
    pan_matches = _with_default_reason(
        find_pan_candidates(text), "pattern_match", "Matched PAN format"
    )
    upi_matches = _with_default_reason(
        find_upi_candidates(text), "pattern_match", "Matched UPI handle format"
    )
    bank_matches = [
        {**m, "confidence": "context_supported"}
        for m in find_bank_account_candidates_with_reasons(text)
    ]

    # Prefer context-backed BANK_ACCOUNT, full UPI IDs, and 91-prefixed PHONE over bare 12-digit numbers
    phone_matches = _with_default_reason(
        [
            m
            for m in find_phone_candidates(text)
            if not _has_overlap(m, bank_matches + upi_matches)
        ],
        "pattern_match",
        "Matched Indian mobile number format",
    )
    aadhaar_all = [
        m
        for m in find_aadhaar_candidates_with_reasons(text)
        if not _has_overlap(m, bank_matches + phone_matches)
    ]
    aadhaar_matches = [m for m in aadhaar_all if m["entity_type"] == "AADHAAR"]
    possible_aadhaar_matches = [
        m for m in aadhaar_all if m["entity_type"] == "POSSIBLE_AADHAAR"
    ]

    detector_results = [
        ("PAN", pan_matches),
        ("AADHAAR", aadhaar_matches),
        ("POSSIBLE_AADHAAR", possible_aadhaar_matches),
        ("PHONE", phone_matches),
        ("UPI", upi_matches),
        ("BANK_ACCOUNT", bank_matches),
    ]

    all_detections = [match for _, matches in detector_results for match in matches]
    masker_inputs = [
        {"entity_type": m["entity_type"], "start": m["start"], "end": m["end"]}
        for m in all_detections
    ]

    try:
        masked_text = mask_text(text, masker_inputs)
        validate_masked_output(text, masker_inputs, masked_text)
    except (ValueError, MaskValidationError) as exc:
        raise MaskValidationError("Masking safety check failed") from exc

    # Build explanation list in left-to-right order to match placeholder numbering
    type_counts: dict[str, int] = {}
    explanations: list[DetectionExplanation] = []
    for m in sorted(all_detections, key=lambda item: (int(item["start"]), int(item["end"]))):
        etype = str(m["entity_type"])
        count = type_counts.get(etype, 0) + 1
        type_counts[etype] = count
        explanations.append(
            DetectionExplanation(
                entity_type=etype,
                confidence=str(m["confidence"]),
                reason=str(m["reason"]),
                placeholder=f"[{etype}_{count}]",
            )
        )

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
        detections=explanations,
        message="Input validated and accepted for scanning.",
    )


def prepare_ai_input(scan_result: ScanResponse) -> str:
    # Extract only validated masked_text so callers cannot pass raw user text directly
    return scan_result.masked_text
