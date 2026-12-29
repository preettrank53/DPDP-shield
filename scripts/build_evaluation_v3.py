import hashlib
import json
from pathlib import Path
import random

ROOT_DIR = Path(__file__).resolve().parent.parent
V3_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v3.jsonl"


def _pan(rng: random.Random, lower: bool = False) -> str:
    p1 = "".join(rng.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=5))
    d = "".join(rng.choices("0123456789", k=4))
    p2 = rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")
    val = f"{p1}{d}{p2}"
    return val.lower() if lower else val


def _aadhaar(rng: random.Random, sep: str = " ") -> str:
    raw = rng.choice("23456789") + "".join(rng.choices("0123456789", k=11))
    if not sep:
        return raw
    return f"{raw[:4]}{sep}{raw[4:8]}{sep}{raw[8:]}"


def _phone(rng: random.Random, style: str = "plain") -> str:
    raw = rng.choice("6789") + "".join(rng.choices("0123456789", k=9))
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
    names = [
        "aarav.sharma", "diya_patel", "vikram94", "sneha.iyer", "manish.k",
        "pooja_nair", "deepak.joshi", "kavita77", "arjun.rao", "meera_desai",
        "tarun.b", "anjali.s", "nitin83", "swati.m", "harish.v", "rekha.p",
    ]
    handles = ("okaxis", "okicici", "okhdfcbank", "oksbi", "ybl", "ibl", "axl", "paytm", "upi")
    return f"{rng.choice(names)}{rng.randint(1, 99)}@{handle or rng.choice(handles)}"


def _bank(rng: random.Random, length: int | None = None) -> str:
    n = length or rng.choice([11, 12, 13, 14, 16])
    return rng.choice("123456789") + "".join(rng.choices("0123456789", k=n - 1))


def _assemble(rec_id: str, group: str, parts: list[tuple[str, str | None]]) -> dict:
    chunks: list[str] = []
    expected: list[dict[str, str | int]] = []
    pos = 0
    for chunk, etype in parts:
        start = pos
        end = start + len(chunk)
        chunks.append(chunk)
        if etype is not None:
            expected.append(
                {"entity_type": etype, "text": chunk, "start": start, "end": end}
            )
        pos = end
    return {"id": rec_id, "group": group, "text": "".join(chunks), "expected_detections": expected}


def _normal_messages(rng: random.Random) -> list[dict]:
    openings = [
        "Hi support team,", "Hello customer care,", "Dear helpdesk,", "Good afternoon,",
        "Hi there,", "Respected sir/madam,", "Hello billing desk,", "Dear clinic team,",
        "Hi KYC team,", "Hello grievance desk,", "Good morning,", "Dear support,",
    ]
    closings = [
        "Please assist at the earliest.", "Kindly confirm once updated.",
        "Let me know the next steps.", "Thank you for your help.",
        "Waiting for your reply.", "Please share an update soon.",
    ]
    out: list[dict] = []
    for i in range(60):
        op = openings[i % len(openings)]
        cl = closings[i % len(closings)]
        kind = i % 10
        if kind == 0:
            p, ph = _pan(rng), _phone(rng, "plain")
            parts = [(f"{op} I noticed an unexpected debit on my card. My PAN is ", None), (p, "PAN"), (" and my mobile number is ", None), (ph, "PHONE"), (f". {cl}", None)]
        elif kind == 1:
            u = _upi(rng)
            parts = [(f"{op} My UPI payment of Rs. 1,450 failed from ", None), (u, "UPI"), (f", but the amount was deducted. {cl}", None)]
        elif kind == 2:
            a, ph = _aadhaar(rng, " "), _phone(rng, "plus91_space")
            parts = [(f"{op} I need to move my dental appointment to Monday. Aadhaar: ", None), (a, "AADHAAR"), (", Contact: ", None), (ph, "PHONE"), (f". {cl}", None)]
        elif kind == 3:
            b = _bank(rng)
            parts = [(f"{op} Please process my insurance refund to bank account number ", None), (b, "BANK_ACCOUNT"), (f". {cl}", None)]
        elif kind == 4:
            ph = _phone(rng, "plus91_hyphen")
            parts = [(f"{op} I changed my SIM and want to update my registered phone to ", None), (ph, "PHONE"), (f". {cl}", None)]
        elif kind == 5:
            p = _pan(rng)
            parts = [(f"{op} My mutual fund KYC got rejected even after submitting PAN ", None), (p, "PAN"), (f". {cl}", None)]
        elif kind == 6:
            a = _aadhaar(rng, " ")
            parts = [(f"{op} Please verify my hospital registration using Aadhaar number ", None), (a, "AADHAAR"), (f". {cl}", None)]
        elif kind == 7:
            u, b = _upi(rng), _bank(rng)
            parts = [(f"{op} Refund failed on UPI ID ", None), (u, "UPI"), (". Please credit my account number ", None), (b, "BANK_ACCOUNT"), (f". {cl}", None)]
        elif kind == 8:
            p, u = _pan(rng), _upi(rng)
            parts = [(f"{op} For wallet upgrade, my PAN card is ", None), (p, "PAN"), (" and linked UPI is ", None), (u, "UPI"), (f". {cl}", None)]
        else:
            ph, a = _phone(rng, "plain"), _aadhaar(rng, " ")
            parts = [(f"{op} Lab report has not arrived yet. Reach me on ", None), (ph, "PHONE"), (" or check Aadhaar ", None), (a, "AADHAAR"), (f". {cl}", None)]
        out.append(_assemble(f"v3_norm_{i:03d}", "normal", parts))
    return out


def _hinglish_messy_messages(rng: random.Random) -> list[dict]:
    out: list[dict] = []
    for i in range(60):
        kind = i % 10
        if kind == 0:
            p = _pan(rng, lower=True)
            ph = _phone(rng, "plain")
            parts = [("bhai kal se app login nhi ho rha pan ", None), (p, "PAN"), (" aur mob ", None), (ph, "PHONE"), (" h plz dekho", None)]
        elif kind == 1:
            a = _aadhaar(rng, rng.choice([" ", "-", ""]))
            parts = [("sir mera adhaar no ", None), (a, "AADHAAR"), (" link karna h jaldi krdo", None)]
        elif kind == 2:
            b = _bank(rng)
            parts = [("mera khata no ", None), (b, "BANK_ACCOUNT"), (" me paisa abhi tak nhi aaya", None)]
        elif kind == 3:
            u = _upi(rng)
            parts = [("refund iss upi pe bhej do ", None), (u, "UPI"), (" pls", None)]
        elif kind == 4:
            ph = _phone(rng, "hyphen")
            parts = [("yaar registered mobile no ", None), (ph, "PHONE"), (" pe otp aa hi nhi rha", None)]
        elif kind == 5:
            p, a = _pan(rng, lower=(i % 2 == 0)), _aadhaar(rng, " ")
            parts = [("kyc ke liye pan no ", None), (p, "PAN"), ("  or aadhar ", None), (a, "AADHAAR"), (" de rha hu", None)]
        elif kind == 6:
            u, ph = _upi(rng), _phone(rng, "zero")
            parts = [("payment atak gaya upi id ", None), (u, "UPI"), (" hai call krna ", None), (ph, "PHONE"), (" pe", None)]
        elif kind == 7:
            b, ph = _bank(rng), _phone(rng, "plain")
            parts = [("bank account ", None), (b, "BANK_ACCOUNT"), (" band ho gaya h mera no ", None), (ph, "PHONE"), (" h", None)]
        elif kind == 8:
            a = _aadhaar(rng, " ")
            parts = [("मेरा आधार नंबर ", None), (a, "AADHAAR"), (" अपडेट करना है कृपया मदद करें", None)]
        else:
            p, u = _pan(rng, lower=True), _upi(rng)
            parts = [("mera pan ", None), (p, "PAN"), (" verify krdo aur cashback ", None), (u, "UPI"), (" me daldo", None)]
        out.append(_assemble(f"v3_hing_{i:03d}", "hinglish_messy", parts))
    return out


def _difficult_formatting_messages(rng: random.Random) -> list[dict]:
    extra_handles = ("kotak", "federal", "airtel", "jio", "indus", "pnb")
    out: list[dict] = []
    for i in range(60):
        kind = i % 10
        if kind == 0:
            p = _pan(rng)
            parts = [("", None), (p, "PAN"), (" - please check why this PAN was flagged.", None)]
        elif kind == 1:
            ph = _phone(rng, "space")
            parts = [("Please call back on \"", None), (ph, "PHONE"), ("\" before 6 PM.", None)]
        elif kind == 2:
            a = _aadhaar(rng, "-")
            parts = [("Patient ID (Aadhaar: ", None), (a, "AADHAAR"), (") needs correction.", None)]
        elif kind == 3:
            cand = _aadhaar(rng, rng.choice(["", " "]))
            parts = [("Here is the 12 digit code I received: ", None), (cand, "POSSIBLE_AADHAAR"), (".", None)]
        elif kind == 4:
            # Labelled uncommon UPI handle (should be caught by context fallback)
            u = _upi(rng, handle=rng.choice(extra_handles))
            parts = [("Send refund to UPI address: ", None), (u, "UPI"), (".", None)]
        elif kind == 5:
            # Unlabelled uncommon UPI handle (real edge case: starter list may miss this!)
            u = _upi(rng, handle=rng.choice(extra_handles))
            parts = [("You can pay directly at ", None), (u, "UPI"), (" anytime.", None)]
        elif kind == 6:
            p = _pan(rng)
            parts = [("Verify (", None), (p, "PAN"), (") immediately!", None)]
        elif kind == 7:
            b = _bank(rng, 14)
            parts = [("Account Details:\n", None), (b, "BANK_ACCOUNT"), ("\nBranch: Pune Main", None)]
        elif kind == 8:
            ph = _phone(rng, "plus91_space")
            parts = [("WhatsApp number:\n", None), (ph, "PHONE"), ("\nAvailable all day.", None)]
        else:
            a, u = _aadhaar(rng, " "), _upi(rng)
            parts = [("Aadhaar:", None), (a, "AADHAAR"), ("; UPI:", None), (u, "UPI"), ("; done.", None)]
        out.append(_assemble(f"v3_diff_{i:03d}", "difficult_formatting", parts))
    return out


def _multi_confusing_messages(rng: random.Random) -> list[dict]:
    out: list[dict] = []
    for i in range(60):
        kind = i % 6
        ref12 = "91" + rng.choice("6789") + "".join(rng.choices("0123456789", k=9))
        ord10 = rng.choice("12345") + "".join(rng.choices("0123456789", k=9))
        if kind == 0:
            p, ph, b = _pan(rng), _phone(rng, "plain"), _bank(rng, 12)
            parts = [
                (f"Bank Name: ICICI Bank\nOrder ID: {ord10}\nReference Number: {ref12}\n\nMy PAN is ", None),
                (p, "PAN"),
                ("\nMobile: ", None),
                (ph, "PHONE"),
                ("\nAccount Number:\n", None),
                (b, "BANK_ACCOUNT"),
                ("\nPlease check.", None),
            ]
        elif kind == 1:
            u, a, ph = _upi(rng), _aadhaar(rng, " "), _phone(rng, "plus91_hyphen")
            parts = [
                (f"Ticket #{ord10}\nTransaction ID: {ref12}\nUPI ID: ", None),
                (u, "UPI"),
                ("\nAadhaar Number: ", None),
                (a, "AADHAAR"),
                ("\nContact: ", None),
                (ph, "PHONE"),
            ]
        elif kind == 2:
            p, u = _pan(rng), _upi(rng)
            parts = [
                ("PAN ", None), (p, "PAN"), (" was entered twice: ", None), (p, "PAN"),
                (". Email copy to help@example.com or pay ", None), (u, "UPI"), (".", None),
            ]
        elif kind == 3:
            cand, ph = _aadhaar(rng, ""), _phone(rng, "plain")
            parts = [
                (f"Invoice INV-{ord10}\nNumber: ", None),
                (cand, "POSSIBLE_AADHAAR"),
                ("\nCall me on ", None),
                (ph, "PHONE"),
                (" if needed.", None),
            ]
        elif kind == 4:
            b, u, p = _bank(rng, 11), _upi(rng), _pan(rng)
            parts = [
                ("Khata No: ", None), (b, "BANK_ACCOUNT"),
                (" | PAN: ", None), (p, "PAN"),
                (" | VPA: ", None), (u, "UPI"),
                (f" | UTR: {ref12}", None),
            ]
        else:
            a, b, ph = _aadhaar(rng, "-"), _bank(rng, 16), _phone(rng, "hyphen")
            parts = [
                ("Patient Aadhaar: ", None), (a, "AADHAAR"),
                ("\nGuardian Phone: ", None), (ph, "PHONE"),
                ("\nHospital Refund A/C: ", None), (b, "BANK_ACCOUNT"),
                (f"\nReceipt Ref: {ref12}", None),
            ]
        out.append(_assemble(f"v3_multi_{i:03d}", "multi_pii_confusing_context", parts))
    return out


def _negative_messages(rng: random.Random) -> list[dict]:
    out: list[dict] = []
    for i in range(60):
        kind = i % 10
        num10 = rng.choice("12345") + "".join(rng.choices("0123456789", k=9))
        ref91 = "91" + rng.choice("6789") + "".join(rng.choices("0123456789", k=9))
        ref12 = "".join(rng.choices("0123456789", k=12))
        if kind == 0:
            txt = f"Order ID: {num10} was placed on 29-12-2026 for Rs. 18,900."
        elif kind == 1:
            txt = f"Bank Name: SBI\nReference Number: {ref91}\nPlease check NEFT status."
        elif kind == 2:
            txt = f"Transaction ID: {ref12} is still pending settlement."
        elif kind == 3:
            txt = f"UTR: {ref91} failed at the clearing house yesterday."
        elif kind == 4:
            txt = f"Invoice Number: {ref91} for INR 42,500 has been generated."
        elif kind == 5:
            dept = ("support", "care", "billing", "feedback", "help", "grievance")[i % 6]
            domain = ("fintechdemo.com", "hospital.org", "retailshop.in", "healthclinic.in", "bankhelp.org", "supportdesk.in")[i // 10 % 6]
            txt = f"Please email your query #{i} to {dept}@{domain} during business hours."
        elif kind == 6:
            handle = ("@dpdp_updates", "@support_india", "@bank_alerts", "@clinic_news", "@service_desk", "@app_status")[i // 10 % 6]
            txt = f"Follow {handle} (notice {i}) on social media for service maintenance alerts."
        elif kind == 7:
            txt = f"Product SKU PRD-{rng.randint(10000, 99999)}-IN is currently out of stock."
        elif kind == 8:
            txt = f"Ticket {num10}: customer asked about branch timings and holiday schedule."
        else:
            topic = ("monthly statement", "branch address", "interest rates", "appointment slots", "KYC checklist", "refund timeline")[i // 10 % 6]
            txt = f"Hello team (ref {i}), how do I check {topic} on the web portal?"
        out.append(_assemble(f"v3_neg_{i:03d}", "negative", [(txt, None)]))
    return out


def main() -> None:
    rng = random.Random(2026122903)
    records = (
        _normal_messages(rng)
        + _hinglish_messy_messages(rng)
        + _difficult_formatting_messages(rng)
        + _multi_confusing_messages(rng)
        + _negative_messages(rng)
    )
    payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n"
    V3_PATH.write_text(payload, encoding="utf-8")
    sha = hashlib.sha256(V3_PATH.read_bytes()).hexdigest()
    print(f"Wrote {len(records)} V3 records to {V3_PATH} (sha256={sha})")


if __name__ == "__main__":
    main()
