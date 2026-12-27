from app.detectors.bank_account_detector import find_bank_account_candidates


def test_find_number_after_account_number():
    text = "My account number is 123456789012"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 21, "end": 33}


def test_find_number_after_bank_account():
    text = "My bank account is 123456789012"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 19, "end": 31}


def test_find_number_after_account_no():
    text = "account no: 98765432109"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 12, "end": 23}


def test_find_number_after_a_c():
    text = "Check a/c 12345678901234"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 10, "end": 24}


def test_find_space_separated_account_number():
    text = "account no 1234 5678 9012"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 11, "end": 25}


def test_find_hyphen_separated_account_number():
    text = "ac no 1234-5678-9012"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 6, "end": 20}


def test_find_two_account_numbers_in_one_message():
    text = "First a/c 123456789012 and second account no 987654321098"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 2
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 10, "end": 22}
    assert matches[1] == {"entity_type": "BANK_ACCOUNT", "start": 45, "end": 57}


def test_ignore_random_long_number_without_context():
    text = "Order reference 1234567890123456 is ready"
    assert find_bank_account_candidates(text) == []


def test_ignore_incomplete_account_number():
    text = "account number 12345678"
    assert find_bank_account_candidates(text) == []


def test_ignore_account_number_in_longer_digit_sequence():
    text = "account number 12345678901234567890"
    assert find_bank_account_candidates(text) == []


def test_ignore_account_words_without_number():
    text = "My bank account is active and working"
    assert find_bank_account_candidates(text) == []


def test_find_hinglish_bank_account_number():
    text = "Mera bank account number 123456789012 hai"
    matches = find_bank_account_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "BANK_ACCOUNT", "start": 25, "end": 37}
