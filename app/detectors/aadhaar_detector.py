import re

# Match 12 digits (plain, space-grouped, or hyphen-grouped) not inside a longer ID
_AADHAAR_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:\d{12}|\d{4} \d{4} \d{4}|\d{4}-\d{4}-\d{4})(?![A-Za-z0-9])"
)


def find_aadhaar_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return start and end positions, not the actual number
    return [
        {
            "entity_type": "AADHAAR",
            "start": match.start(),
            "end": match.end(),
        }
        for match in _AADHAAR_PATTERN.finditer(text)
    ]
