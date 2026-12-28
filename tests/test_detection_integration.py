from app.detectors.aadhaar_detector import find_aadhaar_candidates
from app.detectors.bank_account_detector import find_bank_account_candidates
from app.detectors.pan_detector import find_pan_candidates
from app.detectors.phone_detector import find_phone_candidates
from app.detectors.upi_detector import find_upi_candidates
from app.services.scan_service import process_scan


def test_detector_output_contract_across_all_five_detectors():
    text = (
        "My PAN is QWERT1234Z, Aadhaar is 1234 5678 9012, phone is 9876543210, "
        "UPI is preet@okaxis and bank account is 12345678901."
    )
    all_matches = (
        find_pan_candidates(text)
        + find_aadhaar_candidates(text)
        + find_phone_candidates(text)
        + find_upi_candidates(text)
        + find_bank_account_candidates(text)
    )

    assert len(all_matches) == 5
    for match in all_matches:
        assert set(match.keys()) == {"entity_type", "start", "end"}
        assert isinstance(match["entity_type"], str)
        assert isinstance(match["start"], int)
        assert isinstance(match["end"], int)
        assert 0 <= match["start"] < match["end"] <= len(text)


def test_integration_pan_only():
    result = process_scan("My PAN is QWERT1234Z")
    assert result.detected_types == ["PAN"]
    assert result.detection_count == 1


def test_integration_aadhaar_only():
    result = process_scan("My Aadhaar is 1234 5678 9012")
    assert result.detected_types == ["AADHAAR"]
    assert result.detection_count == 1


def test_integration_phone_only():
    result = process_scan("My phone number is 9876543210")
    assert result.detected_types == ["PHONE"]
    assert result.detection_count == 1


def test_integration_upi_only():
    result = process_scan("My UPI ID is preet@okaxis")
    assert result.detected_types == ["UPI"]
    assert result.detection_count == 1


def test_integration_bank_account_only_no_aadhaar_duplicate():
    result = process_scan("My bank account number is 123456789012")
    assert result.detected_types == ["BANK_ACCOUNT"]
    assert result.detection_count == 1


def test_integration_multiple_different_types():
    result = process_scan("My PAN is QWERT1234Z and my phone is 9876543210")
    assert result.detected_types == ["PAN", "PHONE"]
    assert result.detection_count == 2


def test_integration_all_five_types_together():
    result = process_scan(
        "My PAN is QWERT1234Z, Aadhaar is 1234 5678 9012, phone is 9876543210, "
        "UPI is preet@okaxis and bank account is 12345678901."
    )
    assert result.detected_types == ["PAN", "AADHAAR", "PHONE", "UPI", "BANK_ACCOUNT"]
    assert result.detection_count == 5


def test_integration_messy_hinglish():
    result = process_scan("Mera PAN QWERT1234Z hai aur mera mobile no 9876543210 hai.")
    assert result.detected_types == ["PAN", "PHONE"]
    assert result.detection_count == 2


def test_integration_multiple_occurrences():
    result = process_scan("My PAN is QWERT1234Z and my second PAN is ABCDE1234F.")
    assert result.detected_types == ["PAN"]
    assert result.detection_count == 2


def test_integration_ordinary_message():
    result = process_scan("Hello, how are you? I need help with my account.")
    assert result.detected_types == []
    assert result.detection_count == 0


def test_overlap_upi_with_phone_digits_not_double_counted():
    result = process_scan("My UPI is 9876543210@ybl")
    assert result.detected_types == ["UPI"]
    assert result.detection_count == 1


def test_overlap_ten_digit_bank_account_not_double_counted_as_phone():
    result = process_scan("My bank account number is 9876543210")
    assert result.detected_types == ["BANK_ACCOUNT"]
    assert result.detection_count == 1


def test_false_positives_and_punctuation():
    assert process_scan("Contact me tomorrow").detection_count == 0
    assert process_scan("My email is person@gmail.com").detected_types == ["EMAIL"]
    assert process_scan("The reference number is 1234567890123456").detection_count == 0
    assert process_scan("Mera account check karna hai").detection_count == 0
    assert process_scan("I ordered 123456789012 items").detected_types == ["POSSIBLE_AADHAAR"]

    punctuated = process_scan("PAN:QWERT1234Z;  phone: +91 98765-43210!  UPI:(preet@okaxis)")
    assert punctuated.detected_types == ["PAN", "PHONE", "UPI"]
    assert punctuated.detection_count == 3
