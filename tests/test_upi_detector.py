from app.detectors.upi_detector import find_upi_candidates


def test_find_upi_okaxis():
    text = "My UPI is preet@okaxis"
    matches = find_upi_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "UPI", "start": 10, "end": 22}


def test_find_upi_ybl():
    text = "Pay to 9876543210@ybl"
    matches = find_upi_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "UPI", "start": 7, "end": 21}


def test_find_upi_paytm():
    text = "Send to user.name_1@paytm"
    matches = find_upi_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "UPI", "start": 8, "end": 25}


def test_find_lowercase_upi():
    text = "upi id rahul-12@upi hai"
    matches = find_upi_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "UPI", "start": 7, "end": 19}


def test_find_uppercase_upi():
    text = "UPI IS PREET@OKAXIS"
    matches = find_upi_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "UPI", "start": 7, "end": 19}


def test_find_multiple_upi_ids():
    text = "Try preet@okaxis or 9876543210@ybl"
    matches = find_upi_candidates(text)

    assert len(matches) == 2
    assert matches[0] == {"entity_type": "UPI", "start": 4, "end": 16}
    assert matches[1] == {"entity_type": "UPI", "start": 20, "end": 34}


def test_ignore_ordinary_email_address():
    text = "Email me at person@gmail.com or help@company.in"
    assert find_upi_candidates(text) == []


def test_ignore_incomplete_upi_id():
    text = "Broken preet@ and @ybl"
    assert find_upi_candidates(text) == []


def test_ignore_unsupported_upi_handle():
    text = "My id is preet@unknownbank"
    assert find_upi_candidates(text) == []


def test_ignore_upi_embedded_in_longer_invalid_identifier():
    text = "Invalid foo@bar@ybl and preet@okaxis.com"
    assert find_upi_candidates(text) == []
