import re

# Starter list of common UPI handles; does not cover every bank handle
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


def find_upi_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return start and end positions, not the actual UPI ID
    return [
        {
            "entity_type": "UPI",
            "start": match.start(),
            "end": match.end(),
        }
        for match in _UPI_PATTERN.finditer(text)
    ]
