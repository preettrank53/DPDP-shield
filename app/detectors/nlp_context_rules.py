import re

_STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "in",
        "on",
        "at",
        "to",
        "for",
        "with",
        "is",
        "are",
        "was",
        "not",
        "no",
        "yes",
        "my",
        "your",
        "main",
        "hai",
        "hain",
        "kya",
        "nhi",
        "nahi",
        "aur",
        "mein",
        "se",
        "ko",
        "ka",
        "ki",
        "ke",
        "par",
        "rehta",
        "rehti",
        "bol",
        "raha",
        "rahi",
        "id",
        "no",
        "number",
        "report",
        "portal",
        "app",
        "account",
        "balance",
        "hospital",
        "city",
        "branch",
        "warehouse",
        "office",
        "home",
        "flat",
        "peace",
        "india",
    }
)

_NAME_VALUE = r"(?P<val>[A-Z][a-zA-Z]{1,24}(?:\s+[A-Z][a-zA-Z]{1,24}){0,2})"
_LOC_VALUE = r"(?P<val>[A-Z][a-zA-Z]{2,24}(?:\s+[A-Z][a-zA-Z]{2,24}){0,2})"

_PERSON_PATTERNS = (
    re.compile(rf"(?<![A-Za-z0-9])my\s+name\s+is\s+{_NAME_VALUE}(?![A-Za-z0-9])", re.IGNORECASE),
    re.compile(rf"(?<![A-Za-z0-9])(?:customer|patient)\s+name\s*:\s*{_NAME_VALUE}(?![A-Za-z0-9])", re.IGNORECASE),
    re.compile(rf"(?<![A-Za-z0-9])mera\s+naam\s+{_NAME_VALUE}(?![A-Za-z0-9])", re.IGNORECASE),
    re.compile(rf"(?<![A-Za-z0-9])patient\s+{_NAME_VALUE}(?![A-Za-z0-9])", re.IGNORECASE),
)

_LOCATION_PATTERNS = (
    re.compile(
        rf"(?<![A-Za-z0-9])(?:live\s+in|lives\s+in|living\s+in|located\s+in|current\s+address\s+is\s+in)\s+{_LOC_VALUE}(?![A-Za-z0-9])",
        re.IGNORECASE,
    ),
    re.compile(
        rf"(?<![A-Za-z0-9])(?:location|delivery\s+city|city|branch)\s*:\s*{_LOC_VALUE}(?![A-Za-z0-9])",
        re.IGNORECASE,
    ),
    re.compile(rf"(?<![A-Za-z0-9])(?:mera\s+)?address\s+{_LOC_VALUE}(?![A-Za-z0-9])", re.IGNORECASE),
    re.compile(rf"(?<![A-Za-z0-9]){_LOC_VALUE}\s+mein\s+rehta(?![A-Za-z0-9])", re.IGNORECASE),
    re.compile(rf"(?<![A-Za-z0-9]){_LOC_VALUE}\s+se\s+bol\s+raha(?![A-Za-z0-9])", re.IGNORECASE),
)


def _trim_stop_words(text: str, start: int, end: int) -> tuple[int, int] | None:
    span = text[start:end]
    words = span.split()

    # Strip leading stop words (e.g. "Main" in "Main Ahmedabad mein rehta")
    offset = 0
    while words and words[0].strip(".,!?;:").lower() in _STOP_WORDS:
        first = words.pop(0)
        idx = text.find(first, start + offset, end)
        if idx != -1:
            offset = (idx + len(first)) - start
            while start + offset < end and text[start + offset].isspace():
                offset += 1

    kept: list[str] = []
    for word in words:
        clean = word.strip(".,!?;:")
        # Require capitalized words and stop at filler/verb boundaries
        if not clean or clean.lower() in _STOP_WORDS or not clean[0].isupper():
            break
        kept.append(word)

    if not kept:
        return None
    trimmed = " ".join(kept)
    new_start = start + offset
    return new_start, new_start + len(trimmed)


def find_context_nlp_entities(
    text: str,
    enabled_entities: tuple[str, ...] = ("PERSON", "LOCATION"),
) -> list[dict[str, int | str]]:
    results: list[dict[str, int | str]] = []

    if "PERSON" in enabled_entities:
        for pattern in _PERSON_PATTERNS:
            for m in pattern.finditer(text):
                trimmed = _trim_stop_words(text, m.start("val"), m.end("val"))
                if trimmed:
                    results.append(
                        {
                            "entity_type": "PERSON",
                            "start": trimmed[0],
                            "end": trimmed[1],
                            "confidence": "context_supported",
                            "reason": "Name context rule",
                        }
                    )

    if "LOCATION" in enabled_entities:
        for pattern in _LOCATION_PATTERNS:
            for m in pattern.finditer(text):
                trimmed = _trim_stop_words(text, m.start("val"), m.end("val"))
                if trimmed:
                    results.append(
                        {
                            "entity_type": "LOCATION",
                            "start": trimmed[0],
                            "end": trimmed[1],
                            "confidence": "context_supported",
                            "reason": "Location context rule",
                        }
                    )

    # Deduplicate overlapping context matches
    results.sort(key=lambda r: (int(r["start"]), -(int(r["end"]) - int(r["start"]))))
    deduped: list[dict[str, int | str]] = []
    last_end = -1
    for item in results:
        if int(item["start"]) < last_end:
            continue
        deduped.append(item)
        last_end = int(item["end"])

    return deduped
