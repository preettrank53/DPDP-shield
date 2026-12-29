import re

from app.detectors.context_helper import has_nearby_label

# Starter list of common UPI handles detected even without explicit UPI labels
_UPI_HANDLES = (
    "okaxis",
    "okhdfcbank",
    "oksbi",
    "okicici",
    "ybl",
    "ibl",
    "axl",
    "paytm",
    "upi",
)

_UPI_PATTERN = re.compile(
    r"(?<![A-Za-z0-9._@-])[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)*@(?:"
    + "|".join(_UPI_HANDLES)
    + r")(?![A-Za-z0-9_@-])(?!\.[A-Za-z0-9])",
    re.IGNORECASE,
)

# Plausible UPI handle (letters only, no TLD dot) used only with nearby UPI context
_CONTEXT_UPI_PATTERN = re.compile(
    r"(?<![A-Za-z0-9._@-])[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)*@[A-Za-z]{2,20}(?![A-Za-z0-9_@-])(?!\.[A-Za-z0-9])",
    re.IGNORECASE,
)

_UPI_CONTEXT_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:upi\s*(?:id|address|number|no|handle|details)?|vpa|payment\s+id|send\s+(?:to|on)\s+upi)(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def find_upi_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return start and end positions, not the actual UPI ID
    matches: list[dict[str, int | str]] = [
        {
            "entity_type": "UPI",
            "start": match.start(),
            "end": match.end(),
        }
        for match in _UPI_PATTERN.finditer(text)
    ]

    for match in _CONTEXT_UPI_PATTERN.finditer(text):
        start, end = match.start(), match.end()
        if any(start < int(m["end"]) and int(m["start"]) < end for m in matches):
            continue
        if has_nearby_label(text, start, _UPI_CONTEXT_LABEL_PATTERN):
            matches.append({"entity_type": "UPI", "start": start, "end": end})

    matches.sort(key=lambda item: (int(item["start"]), int(item["end"])))
    return matches
