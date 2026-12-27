from app.detectors.aadhaar_detector import find_aadhaar_candidates_with_reasons
from app.masking.masker import mask_text
from app.safety.output_validator import validate_masked_output
from app.services.scan_service import process_scan


def test_explicit_aadhaar_label_same_line():
    text = "My Aadhaar number is 123456789012."
    matches = find_aadhaar_candidates_with_reasons(text)
    assert len(matches) == 1
    assert matches[0]["entity_type"] == "AADHAAR"
    assert matches[0]["confidence"] == "context_supported"
    assert matches[0]["reason"] == "Explicit Aadhaar label"
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"


def test_aadhaar_label_next_line():
    text = "Aadhaar Number:\n1234 5678 9012"
    matches = find_aadhaar_candidates_with_reasons(text)
    assert len(matches) == 1
    assert matches[0]["entity_type"] == "AADHAAR"
    assert matches[0]["confidence"] == "context_supported"
    assert text[matches[0]["start"] : matches[0]["end"]] == "1234 5678 9012"


def test_aadhaar_label_nearby_line():
    text = "UID No:\nPlease verify below\n1234-5678-9012"
    matches = find_aadhaar_candidates_with_reasons(text)
    assert len(matches) == 1
    assert matches[0]["entity_type"] == "AADHAAR"
    assert text[matches[0]["start"] : matches[0]["end"]] == "1234-5678-9012"


def test_hinglish_and_devanagari_aadhaar_labels():
    hinglish = process_scan("Bhai mera adhar no 1234 5678 9012 hai.")
    assert hinglish.detected_types == ["AADHAAR"]
    assert hinglish.masked_text == "Bhai mera adhar no [AADHAAR_1] hai."

    hindi = process_scan("मेरा आधार नंबर 1234 5678 9012 है।")
    assert hindi.detected_types == ["AADHAAR"]
    assert hindi.masked_text == "मेरा आधार नंबर [AADHAAR_1] है।"


def test_bare_12_digit_candidate_is_possible_aadhaar():
    text = "My number is 123456789012."
    matches = find_aadhaar_candidates_with_reasons(text)
    assert len(matches) == 1
    assert matches[0]["entity_type"] == "POSSIBLE_AADHAAR"
    assert matches[0]["confidence"] == "needs_review"
    assert matches[0]["reason"] == "12-digit format detected without Aadhaar context"


def test_reference_order_and_transaction_ids_not_aadhaar():
    assert find_aadhaar_candidates_with_reasons("Reference Number: 123456789012") == []
    assert find_aadhaar_candidates_with_reasons("Transaction ID: 123456789012") == []
    assert find_aadhaar_candidates_with_reasons("Order ID: 123456789012") == []


def test_bank_account_and_phone_priority_preserved():
    bank_res = process_scan("Bank Account Number: 123456789012")
    assert bank_res.detected_types == ["BANK_ACCOUNT"]
    assert bank_res.detection_count == 1
    assert bank_res.masked_text == "Bank Account Number: [BANK_ACCOUNT_1]"

    phone_res = process_scan("Phone: 919876543210")
    assert phone_res.detected_types == ["PHONE"]
    assert phone_res.detection_count == 1
    assert phone_res.masked_text == "Phone: [PHONE_1]"


def test_multiple_aadhaar_and_unrelated_section_isolation():
    text = (
        "Aadhaar: 123456789012 and second Aadhaar 9876 5432 1098\n\n"
        "Reference Number: 456789012345"
    )
    matches = find_aadhaar_candidates_with_reasons(text)
    assert len(matches) == 2
    assert all(m["entity_type"] == "AADHAAR" for m in matches)

    unrelated = "Aadhaar:\n\n123456789012"
    unrelated_matches = find_aadhaar_candidates_with_reasons(unrelated)
    assert len(unrelated_matches) == 1
    assert unrelated_matches[0]["entity_type"] == "POSSIBLE_AADHAAR"


def test_masking_and_safety_validation_for_possible_aadhaar():
    text = "First 123456789012 and second 987654321098"
    detections = [
        {"entity_type": "POSSIBLE_AADHAAR", "start": 6, "end": 18},
        {"entity_type": "POSSIBLE_AADHAAR", "start": 30, "end": 42},
    ]
    masked = mask_text(text, detections)
    assert masked == "First [POSSIBLE_AADHAAR_1] and second [POSSIBLE_AADHAAR_2]"
    assert "123456789012" not in masked
    assert "987654321098" not in masked
    validate_masked_output(text, detections, masked)
