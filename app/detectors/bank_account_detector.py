import re

_NUMBER_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?P<number>\d(?:[\s-]?\d){8,17})(?![A-Za-z0-9])"
)

_SAME_LINE_CONTEXT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:bank\s+account\s+(?:number|no)|bank\s+account|account\s+number|account\s+no|ac\s+no|a/c\s*(?:number|no)?|khata\s*(?:number|no)?|account)"
    r"(?![A-Za-z0-9])"
    r"[^0-9]{0,25}?"
    r"(?<![A-Za-z0-9])(?P<number>\d(?:[\s-]?\d){8,17})(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_SECTION_HEADING_PATTERN = re.compile(
    r"^\s*(?:bank\s+account\s+details|account\s+details|account\s+information|account\s+info)\s*:?\s*$",
    re.IGNORECASE,
)

_MULTI_LINE_LABEL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:bank\s+account\s+(?:number|no)|bank\s+account|account\s+number|account\s+no|ac\s+no|a/c\s*(?:number|no)?|khata\s*(?:number|no)?)"
    r"(?![A-Za-z0-9])\s*:?\s*$",
    re.IGNORECASE,
)

_NEGATIVE_CONTEXT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:phone|mobile|mob|aadhaar|aadhar|adhar|otp|reference\s*(?:number|no|id)?|ref\s*(?:no|id)?|order\s*(?:id|number|no)?|transaction\s*(?:id|no)?|txn\s*(?:id|no)?|utr|pin\s*code|pincode|ifsc)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)

_LINE_PATTERN = re.compile(r"[^\r\n]*(?:\r?\n|$)")


def _has_negative_before(line: str, number_start: int) -> bool:
    window = line[max(0, number_start - 30) : number_start]
    return bool(_NEGATIVE_CONTEXT_PATTERN.search(window))


def find_bank_account_candidates_with_reasons(text: str) -> list[dict[str, int | str]]:
    results: list[dict[str, int | str]] = []
    active_reason: str | None = None
    remaining_lines = 0

    for line_match in _LINE_PATTERN.finditer(text):
        line_raw = line_match.group(0)
        if not line_raw:
            continue

        line_start = line_match.start()
        line = line_raw.rstrip("\r\n")

        # Blank line ends any active multi-line account section
        if not line.strip():
            active_reason = None
            remaining_lines = 0
            continue

        same_line_matches = [
            m
            for m in _SAME_LINE_CONTEXT_PATTERN.finditer(line)
            if not _NEGATIVE_CONTEXT_PATTERN.search(line[m.start() : m.start("number")])
        ]

        if same_line_matches:
            for m in same_line_matches:
                results.append(
                    {
                        "entity_type": "BANK_ACCOUNT",
                        "start": line_start + m.start("number"),
                        "end": line_start + m.end("number"),
                        "reason": "Explicit account number label",
                    }
                )
            active_reason = None
            remaining_lines = 0
            continue

        if _SECTION_HEADING_PATTERN.match(line):
            active_reason = "Account details section"
            remaining_lines = 3
            continue

        if _MULTI_LINE_LABEL_PATTERN.search(line) and not _NEGATIVE_CONTEXT_PATTERN.search(line):
            active_reason = "Multi-line account context"
            remaining_lines = 2
            continue

        if _NEGATIVE_CONTEXT_PATTERN.search(line) and not _NUMBER_PATTERN.search(line):
            active_reason = None
            remaining_lines = 0
            continue

        if active_reason and remaining_lines > 0:
            line_numbers = [
                m
                for m in _NUMBER_PATTERN.finditer(line)
                if not _has_negative_before(line, m.start("number"))
            ]
            if line_numbers:
                for m in line_numbers:
                    results.append(
                        {
                            "entity_type": "BANK_ACCOUNT",
                            "start": line_start + m.start("number"),
                            "end": line_start + m.end("number"),
                            "reason": active_reason,
                        }
                    )
                remaining_lines -= 1
                continue

            remaining_lines -= 1
            if remaining_lines <= 0:
                active_reason = None

    return results


def find_bank_account_candidates(text: str) -> list[dict[str, int | str]]:
    # Keep the standard detector output contract (entity_type, start, end)
    return [
        {
            "entity_type": item["entity_type"],
            "start": item["start"],
            "end": item["end"],
        }
        for item in find_bank_account_candidates_with_reasons(text)
    ]
