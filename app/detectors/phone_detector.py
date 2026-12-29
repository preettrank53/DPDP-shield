import re

from app.detectors.context_helper import has_nearby_label

# Match 10-digit Indian mobile numbers starting with 6-9, with optional +91/91/0 prefix
_PHONE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9+])(?:\+91[\s-]?|91[\s-]?|0[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![A-Za-z0-9])"
)

_NEGATIVE_PHONE_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:reference\s*(?:number|no|id)?|ref\s*(?:no|id)?|"
    r"transaction\s*(?:id|number|no)?|txn\s*(?:id|number|no)?|"
    r"utr(?:\s*(?:number|no|id))?|"
    r"order\s*(?:id|number|no)?|"
    r"invoice\s*(?:number|no|id)?)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_POSITIVE_PHONE_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:phone\s*(?:number|no)?|mobile\s*(?:number|no)?|mob\s*(?:no)?|"
    r"contact\s*(?:number|no)?|whatsapp\s*(?:number|no)?)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def _is_suppressed_by_negative_context(text: str, start: int) -> bool:
    if not has_nearby_label(text, start, _NEGATIVE_PHONE_LABEL_PATTERN):
        return False

    line_start = text.rfind("\n", 0, start) + 1
    same_line_before = text[max(line_start, start - 50) : start]
    neg_matches = list(_NEGATIVE_PHONE_LABEL_PATTERN.finditer(same_line_before))
    pos_matches = list(_POSITIVE_PHONE_LABEL_PATTERN.finditer(same_line_before))

    if pos_matches and neg_matches:
        return pos_matches[-1].end() < neg_matches[-1].end()
    if pos_matches and not neg_matches:
        return False
    return True


def find_phone_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return start and end positions, not the actual phone number
    return [
        {
            "entity_type": "PHONE",
            "start": match.start(),
            "end": match.end(),
        }
        for match in _PHONE_PATTERN.finditer(text)
        if not _is_suppressed_by_negative_context(text, match.start())
    ]
