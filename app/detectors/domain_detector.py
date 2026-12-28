import re

_EMAIL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9._%+-])"
)

_DOMAIN_RULES: dict[str, tuple[re.Pattern[str], str]] = {
    "IFSC": (
        re.compile(
            r"(?<![A-Za-z0-9])(?:ifsc(?:\s*code)?)\s*[:\-]?\s*(?P<val>[A-Z]{4}0[A-Z0-9]{6})(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
        "IFSC code label",
    ),
    "PATIENT_ID": (
        re.compile(
            r"(?<![A-Za-z0-9])(?:patient\s*(?:id|no|number))\s*[:\-]?\s*(?P<val>[A-Za-z0-9][A-Za-z0-9\-]{2,19})(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
        "Patient ID label",
    ),
    "MEDICAL_RECORD_NUMBER": (
        re.compile(
            r"(?<![A-Za-z0-9])(?:medical\s+record\s*(?:number|no|id)|mrn)\s*[:\-]?\s*(?P<val>[A-Za-z0-9][A-Za-z0-9\-]{2,19})(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
        "Medical record number label",
    ),
    "HEALTH_INSURANCE_ID": (
        re.compile(
            r"(?<![A-Za-z0-9])(?:health\s+insurance\s*(?:id|no|number)|insurance\s*(?:id|no|number)|policy\s*(?:id|no|number))\s*[:\-]?\s*(?P<val>[A-Za-z0-9][A-Za-z0-9\-]{3,23})(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
        "Health insurance ID label",
    ),
    "CUSTOMER_ID": (
        re.compile(
            r"(?<![A-Za-z0-9])(?:customer\s*(?:id|no|number)|cust\s*id)\s*[:\-]?\s*(?P<val>[A-Za-z0-9][A-Za-z0-9\-]{2,19})(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
        "Customer ID label",
    ),
    "ORDER_ID": (
        re.compile(
            r"(?<![A-Za-z0-9])(?:order\s*(?:id|no|number))\s*[:\-]?\s*(?P<val>[A-Za-z0-9][A-Za-z0-9\-]{2,19})(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
        "Order ID label",
    ),
}


def find_email_candidates(text: str) -> list[dict[str, int | str]]:
    return [
        {
            "entity_type": "EMAIL",
            "start": m.start(),
            "end": m.end(),
            "confidence": "format_match",
            "reason": "Matched email address format",
        }
        for m in _EMAIL_PATTERN.finditer(text)
    ]


def find_domain_specific_candidates(
    text: str,
    enabled_entities: tuple[str, ...],
) -> list[dict[str, int | str]]:
    raw_results: list[dict[str, int | str]] = []
    for entity_type in enabled_entities:
        rule = _DOMAIN_RULES.get(entity_type)
        if not rule:
            continue
        pattern, reason = rule
        for m in pattern.finditer(text):
            raw_results.append(
                {
                    "entity_type": entity_type,
                    "start": m.start("val"),
                    "end": m.end("val"),
                    "confidence": "context_supported",
                    "reason": reason,
                }
            )

    # Keep longest span first when two domain rules overlap (e.g. Patient ID: MRN123456)
    raw_results.sort(key=lambda r: (int(r["start"]), -(int(r["end"]) - int(r["start"]))))
    filtered: list[dict[str, int | str]] = []
    last_end = -1
    for item in raw_results:
        if int(item["start"]) < last_end:
            continue
        filtered.append(item)
        last_end = int(item["end"])
    return filtered
