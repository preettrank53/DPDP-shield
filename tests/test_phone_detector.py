from app.detectors.phone_detector import find_phone_candidates


def test_find_plain_phone_number():
    text = "Call me on 9876543210"
    matches = find_phone_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PHONE", "start": 11, "end": 21}


def test_find_space_separated_phone_number():
    text = "Mob: 98765 43210"
    matches = find_phone_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PHONE", "start": 5, "end": 16}


def test_find_hyphen_separated_phone_number():
    text = "Mera mob no 98765-43210 hai"
    matches = find_phone_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PHONE", "start": 12, "end": 23}


def test_find_phone_with_plus_91_prefix():
    text = "Phone +91 98765 43210"
    matches = find_phone_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PHONE", "start": 6, "end": 21}


def test_find_phone_with_91_prefix():
    text = "Contact 919876543210"
    matches = find_phone_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PHONE", "start": 8, "end": 20}


def test_find_phone_with_zero_prefix():
    text = "Number 09876543210"
    matches = find_phone_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PHONE", "start": 7, "end": 18}


def test_find_multiple_phone_numbers():
    text = "Primary 9876543210 and backup +91 87654-32109"
    matches = find_phone_candidates(text)

    assert len(matches) == 2
    assert matches[0] == {"entity_type": "PHONE", "start": 8, "end": 18}
    assert matches[1] == {"entity_type": "PHONE", "start": 30, "end": 45}


def test_ignore_incomplete_phone_number():
    text = "Short number 987654321 and invalid start 5876543210"
    assert find_phone_candidates(text) == []


def test_ignore_phone_embedded_in_longer_digits():
    text = "Ref 987654321012 and 123456789876543210"
    assert find_phone_candidates(text) == []


def test_find_no_phone_in_ordinary_text():
    text = "Please check my account status"
    assert find_phone_candidates(text) == []


def test_ignore_v2_bank_reference_number_false_positive():
    text = (
        "Bank Name: HDFC Bank\n"
        "Reference Number: 918853857511\n"
        "Please check transaction status."
    )
    assert find_phone_candidates(text) == []


def test_ignore_reference_transaction_utr_order_and_invoice_numbers():
    cases = [
        "Reference Number: 919876543210",
        "Transaction ID: 918765432109",
        "UTR: 917654321098",
        "Order ID: 9876543210",
        "Invoice Number: 916543210987",
    ]
    for text in cases:
        assert find_phone_candidates(text) == [], f"Unexpected phone match in: {text}"


def test_keep_real_phone_near_transaction_reference_in_same_message():
    text = "Order ID: 918853857511, Mobile: 9876543210"
    matches = find_phone_candidates(text)
    assert len(matches) == 1
    assert text[matches[0]["start"]:matches[0]["end"]] == "9876543210"


def test_keep_hinglish_phone_with_explicit_label():
    text = "bhai mera registered mobile no 9876543210 hai"
    matches = find_phone_candidates(text)
    assert len(matches) == 1
    assert text[matches[0]["start"]:matches[0]["end"]] == "9876543210"
