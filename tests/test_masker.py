import pytest

from app.masking.masker import mask_text


def test_mask_one_pan():
    text = "My PAN is QWERT1234Z."
    result = mask_text(text, [{"entity_type": "PAN", "start": 10, "end": 20}])
    assert result == "My PAN is [PAN_1]."
    assert "QWERT1234Z" not in result


def test_mask_one_aadhaar():
    text = "My Aadhaar is 1234 5678 9012."
    result = mask_text(text, [{"entity_type": "AADHAAR", "start": 14, "end": 28}])
    assert result == "My Aadhaar is [AADHAAR_1]."
    assert "1234 5678 9012" not in result


def test_mask_one_phone():
    text = "Call me on +91 98765 43210."
    result = mask_text(text, [{"entity_type": "PHONE", "start": 11, "end": 26}])
    assert result == "Call me on [PHONE_1]."
    assert "98765" not in result


def test_mask_one_upi():
    text = "Pay to preet@okaxis!"
    result = mask_text(text, [{"entity_type": "UPI", "start": 7, "end": 19}])
    assert result == "Pay to [UPI_1]!"
    assert "preet@okaxis" not in result


def test_mask_one_bank_account():
    text = "Account no: 123456789012."
    result = mask_text(text, [{"entity_type": "BANK_ACCOUNT", "start": 12, "end": 24}])
    assert result == "Account no: [BANK_ACCOUNT_1]."
    assert "123456789012" not in result


def test_mask_multiple_pan_values():
    text = "First PAN QWERT1234Z and second PAN ABCDE1234F."
    detections = [
        {"entity_type": "PAN", "start": 10, "end": 20},
        {"entity_type": "PAN", "start": 36, "end": 46},
    ]
    result = mask_text(text, detections)
    assert result == "First PAN [PAN_1] and second PAN [PAN_2]."
    assert "QWERT1234Z" not in result
    assert "ABCDE1234F" not in result


def test_mask_multiple_different_pii_types_numbered_separately():
    text = "My PAN is QWERT1234Z, second PAN is ABCDE1234F and phone is 9876543210."
    # Pass detections out of order to verify left-to-right numbering and right-to-left replacement
    detections = [
        {"entity_type": "PHONE", "start": 60, "end": 70},
        {"entity_type": "PAN", "start": 36, "end": 46},
        {"entity_type": "PAN", "start": 10, "end": 20},
    ]
    result = mask_text(text, detections)
    assert result == "My PAN is [PAN_1], second PAN is [PAN_2] and phone is [PHONE_1]."
    assert "QWERT1234Z" not in result
    assert "ABCDE1234F" not in result
    assert "9876543210" not in result


def test_preserve_ordinary_text_when_no_detections():
    text = "Hello, how are you?  I need help!"
    assert mask_text(text, []) == text


def test_preserve_punctuation_and_spaces():
    text = "PAN:  QWERT1234Z,   UPI:(preet@okaxis)!"
    detections = [
        {"entity_type": "PAN", "start": 6, "end": 16},
        {"entity_type": "UPI", "start": 25, "end": 37},
    ]
    assert mask_text(text, detections) == "PAN:  [PAN_1],   UPI:([UPI_1])!"


def test_reject_invalid_positions():
    with pytest.raises(ValueError):
        mask_text("My PAN is QWERT1234Z", [{"entity_type": "PAN", "start": -1, "end": 5}])

    with pytest.raises(ValueError):
        mask_text("My PAN is QWERT1234Z", [{"entity_type": "PAN", "start": 10, "end": 50}])

    with pytest.raises(ValueError):
        mask_text("My PAN is QWERT1234Z", [{"entity_type": "PAN", "start": 10, "end": 10}])

    with pytest.raises(ValueError):
        mask_text("My PAN is QWERT1234Z", [{"entity_type": "PAN", "start": 15, "end": 10}])


def test_reject_overlapping_detection_positions():
    text = "My bank account is 123456789012"
    overlapping = [
        {"entity_type": "BANK_ACCOUNT", "start": 19, "end": 31},
        {"entity_type": "AADHAAR", "start": 19, "end": 31},
    ]
    with pytest.raises(ValueError):
        mask_text(text, overlapping)
