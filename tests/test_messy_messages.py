from fastapi.testclient import TestClient

from app.main import app
from app.services.scan_service import process_scan


def test_messy_hinglish_messages():
    cases = [
        (
            "Bhai mera PAN QWERT1234Z hai.",
            ["PAN"],
            1,
            "Bhai mera PAN [PAN_1] hai.",
            ["QWERT1234Z"],
        ),
        (
            "Mera mobile no 9876543210 hai.",
            ["PHONE"],
            1,
            "Mera mobile no [PHONE_1] hai.",
            ["9876543210"],
        ),
        (
            "Mera Aadhaar 1234 5678 9012 hai.",
            ["AADHAAR"],
            1,
            "Mera Aadhaar [AADHAAR_1] hai.",
            ["1234 5678 9012"],
        ),
        (
            "UPI id preet@okaxis hai.",
            ["UPI"],
            1,
            "UPI id [UPI_1] hai.",
            ["preet@okaxis"],
        ),
        (
            "Mera bank account number 123456789012 hai.",
            ["BANK_ACCOUNT"],
            1,
            "Mera bank account number [BANK_ACCOUNT_1] hai.",
            ["123456789012"],
        ),
        (
            "PAN: QWERT1234Z, phone: 9876543210!",
            ["PAN", "PHONE"],
            2,
            "PAN: [PAN_1], phone: [PHONE_1]!",
            ["QWERT1234Z", "9876543210"],
        ),
        (
            "Hi bhai, mera PAN QWERT1234Z aur Aadhaar 1234 5678 9012 check karna.",
            ["PAN", "AADHAAR"],
            2,
            "Hi bhai, mera PAN [PAN_1] aur Aadhaar [AADHAAR_1] check karna.",
            ["QWERT1234Z", "1234 5678 9012"],
        ),
        (
            "My PAN is QWERT1234Z. Please check it.",
            ["PAN"],
            1,
            "My PAN is [PAN_1]. Please check it.",
            ["QWERT1234Z"],
        ),
        (
            "Phone-9876543210, PAN-QWERT1234Z.",
            ["PAN", "PHONE"],
            2,
            "Phone-[PHONE_1], PAN-[PAN_1].",
            ["9876543210", "QWERT1234Z"],
        ),
        (
            "Mera UPI ID preet@okaxis hai aur mobile 9876543210 hai.",
            ["PHONE", "UPI"],
            2,
            "Mera UPI ID [UPI_1] hai aur mobile [PHONE_1] hai.",
            ["preet@okaxis", "9876543210"],
        ),
    ]

    for text, expected_types, expected_count, expected_masked, secrets in cases:
        result = process_scan(text)
        assert result.detected_types == expected_types
        assert result.detection_count == expected_count
        assert result.masked_text == expected_masked
        for secret in secrets:
            assert secret not in result.masked_text


def test_unusual_spacing_punctuation_and_multiline():
    assert process_scan("QWERT1234Z").masked_text == "[PAN_1]"
    assert process_scan("  QWERT1234Z  ").masked_text == "  [PAN_1]  "
    assert process_scan("PAN:QWERT1234Z; phone:(9876543210)?").masked_text == (
        "PAN:[PAN_1]; phone:([PHONE_1])?"
    )
    assert process_scan("[preet@okaxis]!").masked_text == "[[UPI_1]]!"

    multiline = "Line 1: PAN QWERT1234Z\nLine 2: Phone +91 98765 43210\nLine 3: Thanks."
    masked_multi = process_scan(multiline).masked_text
    assert masked_multi == "Line 1: PAN [PAN_1]\nLine 2: Phone [PHONE_1]\nLine 3: Thanks."


def test_multiple_and_repeated_occurrences():
    repeated = process_scan("PAN QWERT1234Z and again QWERT1234Z.")
    assert repeated.detected_types == ["PAN"]
    assert repeated.detection_count == 2
    assert repeated.masked_text == "PAN [PAN_1] and again [PAN_2]."

    two_phones = process_scan("Call 9876543210 or +91 87654 32109.")
    assert two_phones.detected_types == ["PHONE"]
    assert two_phones.detection_count == 2
    assert two_phones.masked_text == "Call [PHONE_1] or [PHONE_2]."

    mixed = process_scan(
        "PAN QWERT1234Z, phone 9876543210, PAN ABCDE1234F, phone 8765432109."
    )
    assert mixed.detected_types == ["PAN", "PHONE"]
    assert mixed.detection_count == 4
    assert mixed.masked_text == (
        "PAN [PAN_1], phone [PHONE_1], PAN [PAN_2], phone [PHONE_2]."
    )


def test_unicode_devanagari_text_preserves_positions():
    text = "नमस्ते, मेरा PAN QWERT1234Z है।"
    result = process_scan(text)
    assert result.detected_types == ["PAN"]
    assert result.detection_count == 1
    assert result.masked_text == "नमस्ते, मेरा PAN [PAN_1] है।"
    assert "QWERT1234Z" not in result.masked_text


def test_91_prefixed_12_digit_phone_does_not_conflict_with_aadhaar():
    result = process_scan("Registered mobile: 919876543210!")
    assert result.detected_types == ["PHONE"]
    assert result.detection_count == 1
    assert result.masked_text == "Registered mobile: [PHONE_1]!"
    assert "919876543210" not in result.masked_text


def test_api_never_returns_original_text_on_masking_failure(monkeypatch):
    def broken_pan_detector(_text: str) -> list[dict[str, int | str]]:
        # Out-of-bounds span forces mask_text() to fail
        return [{"entity_type": "PAN", "start": 0, "end": 9999}]

    monkeypatch.setattr("app.services.scan_service.find_pan_candidates", broken_pan_detector)
    client = TestClient(app, raise_server_exceptions=False)
    secret_text = "Secret PAN QWERT1234Z must not leak"
    response = client.post("/v1/scan", json={"text": secret_text})

    assert response.status_code == 500
    assert secret_text not in response.text
    assert "QWERT1234Z" not in response.text
