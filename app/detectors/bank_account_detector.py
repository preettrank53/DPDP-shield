import re

# Require an account-related phrase within 25 non-digit characters before a 9-18 digit number
_BANK_ACCOUNT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:bank\s+account|account\s+number|account\s+no|ac\s+no|a/c|account|khata)"
    r"(?![A-Za-z0-9])"
    r"[^0-9]{0,25}?"
    r"(?<![A-Za-z0-9])(?P<number>\d(?:[\s-]?\d){8,17})(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def find_bank_account_candidates(text: str) -> list[dict[str, int | str]]:
    # Only return positions of the account number itself, not the surrounding words
    return [
        {
            "entity_type": "BANK_ACCOUNT",
            "start": match.start("number"),
            "end": match.end("number"),
        }
        for match in _BANK_ACCOUNT_PATTERN.finditer(text)
    ]
