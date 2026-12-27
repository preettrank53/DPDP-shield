import re

# Match 10-digit Indian mobile numbers starting with 6-9, with optional +91/91/0 prefix
_PHONE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9+])(?:\+91[\s-]?|91[\s-]?|0[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![A-Za-z0-9])"
)


def find_phone_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return start and end positions, not the actual phone number
    return [
        {
            "entity_type": "PHONE",
            "start": match.start(),
            "end": match.end(),
        }
        for match in _PHONE_PATTERN.finditer(text)
    ]
