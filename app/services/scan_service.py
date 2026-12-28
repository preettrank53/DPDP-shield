import re
from uuid import uuid4

from app.config.domain_profiles import DEFAULT_DOMAIN, get_domain_profile
from app.detectors.aadhaar_detector import find_aadhaar_candidates_with_reasons
from app.detectors.bank_account_detector import find_bank_account_candidates_with_reasons
from app.detectors.context_helper import has_nearby_label
from app.detectors.domain_detector import find_domain_specific_candidates, find_email_candidates
from app.detectors.nlp_context_rules import find_context_nlp_entities
from app.detectors.nlp_detector import find_nlp_entities
from app.detectors.pan_detector import find_pan_candidates
from app.detectors.phone_detector import find_phone_candidates
from app.detectors.upi_detector import find_upi_candidates
from app.masking.masker import mask_text
from app.safety.output_validator import MaskValidationError, validate_masked_output
from app.schemas.scan import DetectionExplanation, ScanResponse

_PAN_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:permanent\s+account\s+number|pan\s*(?:number|no|card|details)?)(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_PHONE_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:phone\s*(?:number|no)?|mobile\s*(?:number|no|details)?|contact\s+(?:number|no)|whatsapp\s*(?:number|no)?|mob\s*(?:no)?)(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_UPI_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:upi\s*(?:id|number|no|details)?|vpa|payment\s+id)(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def _has_overlap(candidate: dict[str, int | str], higher_priority: list[dict[str, int | str]]) -> bool:
    c_start = int(candidate["start"])
    c_end = int(candidate["end"])
    return any(
        c_start < int(other["end"]) and int(other["start"]) < c_end
        for other in higher_priority
    )


def _classify_format_or_context(
    text: str,
    matches: list[dict[str, int | str]],
    label_pattern: re.Pattern[str],
    context_reason: str,
    format_reason: str,
) -> list[dict[str, int | str]]:
    classified: list[dict[str, int | str]] = []
    for m in matches:
        if has_nearby_label(text, int(m["start"]), label_pattern):
            classified.append({**m, "confidence": "context_supported", "reason": context_reason})
        else:
            classified.append({**m, "confidence": "format_match", "reason": format_reason})
    return classified


def detect_entities(
    text: str,
    domain: str = DEFAULT_DOMAIN,
    include_nlp: bool = True,
    include_email: bool = True,
) -> list[dict[str, int | str]]:
    profile = get_domain_profile(domain)

    pan_matches = _classify_format_or_context(
        text,
        find_pan_candidates(text),
        _PAN_LABEL_PATTERN,
        "Explicit PAN label",
        "Matched PAN format",
    )
    upi_matches = _classify_format_or_context(
        text,
        find_upi_candidates(text),
        _UPI_LABEL_PATTERN,
        "Explicit UPI label",
        "Matched UPI handle format",
    )
    bank_matches = [
        {**m, "confidence": "context_supported"}
        for m in find_bank_account_candidates_with_reasons(text)
    ]

    # Prefer context-backed BANK_ACCOUNT, full UPI IDs, and 91-prefixed PHONE over bare 12-digit numbers
    phone_candidates = [
        m
        for m in find_phone_candidates(text)
        if not _has_overlap(m, bank_matches + upi_matches)
    ]
    phone_matches = _classify_format_or_context(
        text,
        phone_candidates,
        _PHONE_LABEL_PATTERN,
        "Mobile number label",
        "Matched Indian mobile number format",
    )
    aadhaar_all = [
        m
        for m in find_aadhaar_candidates_with_reasons(text)
        if not _has_overlap(m, bank_matches + phone_matches)
    ]

    structured_matches = pan_matches + aadhaar_all + phone_matches + upi_matches + bank_matches

    email_matches: list[dict[str, int | str]] = []
    if include_email and "EMAIL" in profile.common_entities:
        email_matches = [
            m for m in find_email_candidates(text) if not _has_overlap(m, structured_matches)
        ]

    domain_matches = [
        m
        for m in find_domain_specific_candidates(text, profile.domain_entities)
        if not _has_overlap(m, structured_matches + email_matches)
    ]

    nlp_matches: list[dict[str, int | str]] = []
    if include_nlp:
        taken = structured_matches + email_matches + domain_matches
        context_nlp_matches = [
            m
            for m in find_context_nlp_entities(text, profile.common_entities)
            if not _has_overlap(m, taken)
        ]
        spacy_nlp_matches = [
            m
            for m in find_nlp_entities(text, profile.common_entities)
            if not _has_overlap(m, taken + context_nlp_matches)
        ]
        nlp_matches = context_nlp_matches + spacy_nlp_matches

    all_detections = structured_matches + email_matches + domain_matches + nlp_matches
    all_detections.sort(key=lambda item: (int(item["start"]), int(item["end"])))
    return all_detections


def process_scan(text: str, domain: str = DEFAULT_DOMAIN) -> ScanResponse:
    profile = get_domain_profile(domain)
    all_detections = detect_entities(text, domain=profile.name)
    masker_inputs = [
        {"entity_type": m["entity_type"], "start": m["start"], "end": m["end"]}
        for m in all_detections
    ]

    try:
        masked_text = mask_text(text, masker_inputs)
        validate_masked_output(text, masker_inputs, masked_text)
    except (ValueError, MaskValidationError) as exc:
        raise MaskValidationError("Masking safety check failed") from exc

    type_counts: dict[str, int] = {}
    explanations: list[DetectionExplanation] = []
    for m in all_detections:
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

    ordered_types = (
        "PAN",
        "AADHAAR",
        "POSSIBLE_AADHAAR",
        "PHONE",
        "UPI",
        "BANK_ACCOUNT",
        "EMAIL",
        "PERSON",
        "LOCATION",
        "IFSC",
        "PATIENT_ID",
        "MEDICAL_RECORD_NUMBER",
        "HEALTH_INSURANCE_ID",
        "CUSTOMER_ID",
        "ORDER_ID",
    )
    present_types = {str(m["entity_type"]) for m in all_detections}
    detected_types = [t for t in ordered_types if t in present_types]

    # Never send the user's text or detected values back
    return ScanResponse(
        request_id=str(uuid4()),
        status="received",
        domain=profile.name,
        original_length=len(text),
        detected_types=detected_types,
        detection_count=len(all_detections),
        masked_text=masked_text,
        detections=explanations,
        message="Input validated and accepted for scanning.",
    )
