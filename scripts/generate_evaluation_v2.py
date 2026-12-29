import json
from pathlib import Path
import random

ROOT_DIR = Path(__file__).resolve().parent.parent
V1_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v1.jsonl"
V2_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v2.jsonl"

SUPPORTED_UPI_HANDLES = ("okaxis", "okicici", "okhdfcbank", "oksbi", "ybl", "ibl", "axl", "paytm", "upi")
EDGE_UPI_HANDLES = ("kotak", "federal", "airtel")


def _pan(rng: random.Random, lowercase: bool = False) -> str:
    letters1 = "".join(rng.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=5))
    digits = "".join(rng.choices("0123456789", k=4))
    last = rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")
    val = f"{letters1}{digits}{last}"
    return val.lower() if lowercase else val


def _aadhaar(rng: random.Random, sep: str = " ") -> str:
    first = rng.choice("23456789")
    rest = "".join(rng.choices("0123456789", k=11))
    raw = first + rest
    if not sep:
        return raw
    return f"{raw[:4]}{sep}{raw[4:8]}{sep}{raw[8:]}"


def _phone(rng: random.Random, style: str = "plain") -> str:
    first = rng.choice("6789")
    rest = "".join(rng.choices("0123456789", k=9))
    raw = first + rest
    if style == "plain":
        return raw
    if style == "plus91_space":
        return f"+91 {raw[:5]} {raw[5:]}"
    if style == "plus91_hyphen":
        return f"+91-{raw}"
    if style == "zero":
        return f"0{raw}"
    if style == "hyphen":
        return f"{raw[:5]}-{raw[5:]}"
    return f"{raw[:5]} {raw[5:]}"


def _upi(rng: random.Random, handle: str | None = None) -> str:
    user = rng.choice(
        ["rahul.k", "priya92", "amit.v", "neha_s", "rohan.pay", "kiran88", "suresh.m", "anita.d"]
    )
    suffix = rng.randint(10, 99)
    chosen_handle = handle or rng.choice(SUPPORTED_UPI_HANDLES)
    return f"{user}{suffix}@{chosen_handle}"


def _bank(rng: random.Random, length: int | None = None) -> str:
    n = length or rng.choice([11, 12, 14, 16])
    return "".join(rng.choices("123456789", k=1)) + "".join(rng.choices("0123456789", k=n - 1))


def _build_record(
    record_id: str,
    group: str,
    parts: list[tuple[str, str | None]],
) -> dict:
    """Assemble text and exact ground-truth spans without calling any detector."""
    text_chunks: list[str] = []
    expected: list[dict[str, str | int]] = []
    cursor = 0

    for chunk, entity_type in parts:
        start = cursor
        end = start + len(chunk)
        text_chunks.append(chunk)
        if entity_type is not None:
            expected.append(
                {
                    "entity_type": entity_type,
                    "text": chunk,
                    "start": start,
                    "end": end,
                }
            )
        cursor = end

    return {
        "id": record_id,
        "group": group,
        "text": "".join(text_chunks),
        "expected_detections": expected,
    }


def _gen_normal(rng: random.Random, idx: int) -> dict:
    scenario = idx % 5
    if scenario == 0:
        pan = _pan(rng)
        phone = _phone(rng, rng.choice(["plain", "plus91_space"]))
        return _build_record(
            f"v2_norm_{idx:03d}",
            "normal",
            [
                ("Hello support team, my KYC verification is pending. My PAN is ", None),
                (pan, "PAN"),
                (" and my registered mobile number is ", None),
                (phone, "PHONE"),
                (". Please check.", None),
            ],
        )
    if scenario == 1:
        upi = _upi(rng)
        phone = _phone(rng, "plain")
        return _build_record(
            f"v2_norm_{idx:03d}",
            "normal",
            [
                ("My UPI transfer failed today. Payment was sent from UPI ID ", None),
                (upi, "UPI"),
                (". You can reach me on ", None),
                (phone, "PHONE"),
                (" for confirmation.", None),
            ],
        )
    if scenario == 2:
        aadhaar = _aadhaar(rng, " ")
        phone = _phone(rng, "plus91_hyphen")
        return _build_record(
            f"v2_norm_{idx:03d}",
            "normal",
            [
                ("Dear clinic desk, please reschedule my appointment. My Aadhaar number is ", None),
                (aadhaar, "AADHAAR"),
                (" and my contact number is ", None),
                (phone, "PHONE"),
                (".", None),
            ],
        )
    if scenario == 3:
        bank = _bank(rng)
        upi = _upi(rng)
        return _build_record(
            f"v2_norm_{idx:03d}",
            "normal",
            [
                ("I want to update my refund details.\nBank Account Number: ", None),
                (bank, "BANK_ACCOUNT"),
                ("\nAlternate UPI ID: ", None),
                (upi, "UPI"),
                ("\nThank you.", None),
            ],
        )
    pan = _pan(rng)
    return _build_record(
        f"v2_norm_{idx:03d}",
        "normal",
        [
            ("Please link my PAN card ", None),
            (pan, "PAN"),
            (" with my savings profile.", None),
        ],
    )


def _gen_hinglish_messy(rng: random.Random, idx: int) -> dict:
    scenario = idx % 5
    if scenario == 0:
        pan = _pan(rng, lowercase=rng.choice([True, False]))
        phone = _phone(rng, rng.choice(["plain", "hyphen"]))
        return _build_record(
            f"v2_hing_{idx:03d}",
            "hinglish_messy",
            [
                ("bhai mera pan no ye hai ", None),
                (pan, "PAN"),
                (" aur mera registered number ", None),
                (phone, "PHONE"),
                (" hai jaldi check krdo", None),
            ],
        )
    if scenario == 1:
        aadhaar = _aadhaar(rng, rng.choice([" ", "-", ""]))
        return _build_record(
            f"v2_hing_{idx:03d}",
            "hinglish_messy",
            [
                ("sir aadhaar number update karna hai   mera aadhaar ", None),
                (aadhaar, "AADHAAR"),
                ("  hai please help", None),
            ],
        )
    if scenario == 2:
        bank = _bank(rng)
        phone = _phone(rng, "zero")
        return _build_record(
            f"v2_hing_{idx:03d}",
            "hinglish_messy",
            [
                ("mera khata number\n", None),
                (bank, "BANK_ACCOUNT"),
                ("\nmobile no ", None),
                (phone, "PHONE"),
                (" par otp nahi aa raha", None),
            ],
        )
    if scenario == 3:
        upi = _upi(rng)
        pan = _pan(rng, lowercase=True)
        return _build_record(
            f"v2_hing_{idx:03d}",
            "hinglish_messy",
            [
                ("upi id ", None),
                (upi, "UPI"),
                (" pe refund bhejo aur pan ", None),
                (pan, "PAN"),
                (" verify kar lena", None),
            ],
        )
    aadhaar = _aadhaar(rng, " ")
    phone = _phone(rng, "plus91_space")
    return _build_record(
        f"v2_hing_{idx:03d}",
        "hinglish_messy",
        [
            ("मेरा आधार नंबर ", None),
            (aadhaar, "AADHAAR"),
            (" है और मोबाइल ", None),
            (phone, "PHONE"),
            (" है।", None),
        ],
    )


def _gen_difficult(rng: random.Random, idx: int) -> dict:
    scenario = idx % 6
    if scenario == 0:
        # Punctuation and start/end placement
        pan = _pan(rng)
        upi = _upi(rng)
        return _build_record(
            f"v2_diff_{idx:03d}",
            "difficult_formatting",
            [
                ("", None),
                (pan, "PAN"),
                (" is my PAN (please verify), and refund to ", None),
                (upi, "UPI"),
                (".", None),
            ],
        )
    if scenario == 1:
        # Unlabelled 12-digit number -> POSSIBLE_AADHAAR
        cand = _aadhaar(rng, rng.choice(["", " "]))
        return _build_record(
            f"v2_diff_{idx:03d}",
            "difficult_formatting",
            [
                ("My number is ", None),
                (cand, "POSSIBLE_AADHAAR"),
                (" please check my status.", None),
            ],
        )
    if scenario == 2:
        # Long multiline ticket with bank name at top, unrelated order ID, and labelled account later
        order_id = f"ORD-{rng.randint(100000, 999999)}"
        bank = _bank(rng, 12)
        phone = _phone(rng, "plus91_space")
        return _build_record(
            f"v2_diff_{idx:03d}",
            "difficult_formatting",
            [
                (f"Bank Name: Axis Bank\nOrder Ref: {order_id}\nIssue: Refund delayed\n\nCustomer Contact:\nPhone: ", None),
                (phone, "PHONE"),
                ("\n\nAccount Details:\n", None),
                (bank, "BANK_ACCOUNT"),
                ("\nPlease resolve soon.", None),
            ],
        )
    if scenario == 3:
        # Repeated same identifier in one message
        pan = _pan(rng)
        return _build_record(
            f"v2_diff_{idx:03d}",
            "difficult_formatting",
            [
                ("First PAN entry: ", None),
                (pan, "PAN"),
                (". Confirming again, PAN is ", None),
                (pan, "PAN"),
                (".", None),
            ],
        )
    if scenario == 4:
        # Edge UPI handle (tests real handle coverage without tuning)
        upi = _upi(rng, handle=rng.choice(EDGE_UPI_HANDLES))
        return _build_record(
            f"v2_diff_{idx:03d}",
            "difficult_formatting",
            [
                ("Please send cashback to my UPI ID ", None),
                (upi, "UPI"),
                (" today.", None),
            ],
        )
    # Multiple identifiers on adjacent lines
    pan = _pan(rng)
    aadhaar = _aadhaar(rng, "-")
    phone = _phone(rng, "hyphen")
    return _build_record(
        f"v2_diff_{idx:03d}",
        "difficult_formatting",
        [
            ("PAN: ", None),
            (pan, "PAN"),
            ("\nAadhaar: ", None),
            (aadhaar, "AADHAAR"),
            ("\nMobile: ", None),
            (phone, "PHONE"),
        ],
    )


def _gen_negative(rng: random.Random, idx: int) -> dict:
    scenario = idx % 6
    if scenario == 0:
        order_10 = f"{rng.choice('12345')}{''.join(rng.choices('0123456789', k=9))}"
        text = f"My order ID is {order_10} placed on 29/12/2026 for Rs. 24,500."
    elif scenario == 1:
        ref_12 = "".join(rng.choices("0123456789", k=12))
        text = f"Bank Name: HDFC Bank\nReference Number: {ref_12}\nPlease check transaction status."
    elif scenario == 2:
        txn_12 = "".join(rng.choices("0123456789", k=12))
        text = f"Transaction ID: {txn_12} failed with error code ERR-504."
    elif scenario == 3:
        inv = f"INV-2026-{rng.randint(10000, 99999)}"
        amt = rng.randint(1000, 99999)
        text = f"Invoice {inv} for INR {amt} was emailed to billing@company.com."
    elif scenario == 4:
        sku = f"PRD-{rng.randint(1000, 9999)}-XY"
        text = f"Product {sku} is out of stock at our Mumbai warehouse."
    else:
        text = "Hi team, I need help resetting my dashboard password and checking delivery timings."
    return _build_record(f"v2_neg_{idx:03d}", "negative", [(text, None)])


def main() -> None:
    rng = random.Random(20261229)
    v1_texts = {
        json.loads(line)["text"]
        for line in V1_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }

    records: list[dict] = []
    for i in range(250):
        records.append(_gen_normal(rng, i))
    for i in range(250):
        records.append(_gen_hinglish_messy(rng, i))
    for i in range(250):
        records.append(_gen_difficult(rng, i))
    for i in range(250):
        records.append(_gen_negative(rng, i))

    for rec in records:
        assert rec["text"] not in v1_texts, f"Overlap with V1 in {rec['id']}"
        for item in rec["expected_detections"]:
            assert rec["text"][item["start"]:item["end"]] == item["text"]

    V2_PATH.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {len(records)} V2 records at {V2_PATH}")


if __name__ == "__main__":
    main()
