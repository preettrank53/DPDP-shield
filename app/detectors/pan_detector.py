import re

# Avoid matching PAN patterns inside longer words or numbers
_PAN_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]{5}[0-9]{4}[A-Za-z](?![A-Za-z0-9])"
)


def find_pan_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return start and end positions, not the actual PAN
    return [
        {
            "entity_type": "PAN",
            "start": match.start(),
            "end": match.end(),
        }
        for match in _PAN_PATTERN.finditer(text)
    ]
