import re

_AADHAAR_NUMBER_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:\d{12}|\d{4} \d{4} \d{4}|\d{4}-\d{4}-\d{4})(?![A-Za-z0-9])"
)

_STRONG_LABEL_WORDS = (
    r"(?:aadhaar\s*(?:number|no)?|aadhar\s*(?:number|no)?|adhaar\s*(?:number|no)?|adhar\s*(?:number|no)?|"
    r"uid\s*(?:number|no)|आधार\s*(?:नंबर)?)"
)

_STRONG_LABEL_PATTERN = re.compile(
    rf"(?<![A-Za-z0-9]){_STRONG_LABEL_WORDS}(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_MULTI_LINE_AADHAAR_LABEL_PATTERN = re.compile(
    rf"(?<![A-Za-z0-9]){_STRONG_LABEL_WORDS}(?![A-Za-z0-9])\s*:?\s*$",
    re.IGNORECASE,
)

_NEGATIVE_CONTEXT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:reference\s*(?:number|no|id)?|ref\s*(?:no|id)?|order\s*(?:id|number|no)?|"
    r"transaction\s*(?:id|no)?|txn\s*(?:id|no)?|utr|phone|mobile|mob|otp|ifsc|"
    r"pin\s*code|pincode|bank\s+account|account\s*(?:number|no)?|a/c|ac\s+no|khata)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_LINE_PATTERN = re.compile(r"[^\r\n]*(?:\r?\n|$)")


def _window_before(line: str, pos: int, size: int = 35) -> str:
    return line[max(0, pos - size) : pos]


def find_aadhaar_candidates_with_reasons(text: str) -> list[dict[str, int | str]]:
    results: list[dict[str, int | str]] = []
    aadhaar_context_lines = 0
    negative_context_lines = 0

    for line_match in _LINE_PATTERN.finditer(text):
        line_raw = line_match.group(0)
        if not line_raw:
            continue

        line_start = line_match.start()
        line = line_raw.rstrip("\r\n")

        # Blank line ends any multi-line Aadhaar or negative label context
        if not line.strip():
            aadhaar_context_lines = 0
            negative_context_lines = 0
            continue

        line_numbers = list(_AADHAAR_NUMBER_PATTERN.finditer(line))

        if not line_numbers:
            if _MULTI_LINE_AADHAAR_LABEL_PATTERN.search(line):
                aadhaar_context_lines = 2
                negative_context_lines = 0
            elif _NEGATIVE_CONTEXT_PATTERN.search(line):
                aadhaar_context_lines = 0
                negative_context_lines = 1
            else:
                if aadhaar_context_lines > 0:
                    aadhaar_context_lines -= 1
                negative_context_lines = 0
            continue

        for m in line_numbers:
            window = _window_before(line, m.start())
            if _STRONG_LABEL_PATTERN.search(window):
                results.append(
                    {
                        "entity_type": "AADHAAR",
                        "start": line_start + m.start(),
                        "end": line_start + m.end(),
                        "confidence": "context_supported",
                        "reason": "Explicit Aadhaar label",
                    }
                )
            elif _NEGATIVE_CONTEXT_PATTERN.search(window) or negative_context_lines > 0:
                # Clearly labelled as reference/order/transaction/account/phone; skip
                continue
            elif aadhaar_context_lines > 0:
                results.append(
                    {
                        "entity_type": "AADHAAR",
                        "start": line_start + m.start(),
                        "end": line_start + m.end(),
                        "confidence": "context_supported",
                        "reason": "Explicit Aadhaar label",
                    }
                )
            else:
                results.append(
                    {
                        "entity_type": "POSSIBLE_AADHAAR",
                        "start": line_start + m.start(),
                        "end": line_start + m.end(),
                        "confidence": "needs_review",
                        "reason": "12-digit format detected without Aadhaar context",
                    }
                )

        if aadhaar_context_lines > 0:
            aadhaar_context_lines -= 1
        negative_context_lines = 0

    return results


def find_aadhaar_candidates(text: str) -> list[dict[str, int | str]]:
    return [
        {
            "entity_type": item["entity_type"],
            "start": item["start"],
            "end": item["end"],
        }
        for item in find_aadhaar_candidates_with_reasons(text)
    ]
