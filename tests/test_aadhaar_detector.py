from app.detectors.aadhaar_detector import find_aadhaar_candidates


def test_find_continuous_aadhaar_candidate():
    text = "Mera Aadhaar 123456789012 hai"
    matches = find_aadhaar_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "AADHAAR", "start": 13, "end": 25}


def test_find_space_separated_aadhaar_candidate():
    text = "My Aadhaar is 1234 5678 9012"
    matches = find_aadhaar_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "AADHAAR", "start": 14, "end": 28}


def test_find_hyphen_separated_aadhaar_candidate():
    text = "Aadhaar no: 1234-5678-9012"
    matches = find_aadhaar_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "AADHAAR", "start": 12, "end": 26}


def test_find_multiple_aadhaar_candidates():
    text = "First 123456789012 and second 9876 5432 1098"
    matches = find_aadhaar_candidates(text)

    assert len(matches) == 2
    assert matches[0] == {"entity_type": "POSSIBLE_AADHAAR", "start": 6, "end": 18}
    assert matches[1] == {"entity_type": "POSSIBLE_AADHAAR", "start": 30, "end": 44}


def test_ignore_incomplete_aadhaar_number():
    text = "Incomplete 12345678901 and 1234 5678 901"
    assert find_aadhaar_candidates(text) == []


def test_ignore_longer_numeric_sequence():
    text = "Account number 1234567890123456"
    assert find_aadhaar_candidates(text) == []


def test_ignore_aadhaar_embedded_in_longer_identifier():
    text = "Ref ID123456789012 and 123456789012AB"
    assert find_aadhaar_candidates(text) == []


def test_find_no_aadhaar_in_ordinary_text():
    text = "Bhai kal college aana hai"
    assert find_aadhaar_candidates(text) == []
