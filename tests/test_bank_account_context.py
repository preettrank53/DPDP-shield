from fastapi.testclient import TestClient

from app.detectors.bank_account_detector import (
    find_bank_account_candidates,
    find_bank_account_candidates_with_reasons,
)
from app.main import app
from app.services.scan_service import process_scan

client = TestClient(app)


def test_same_line_account_label():
    text = "Account Number: 123456789012"
    matches = find_bank_account_candidates_with_reasons(text)
    assert len(matches) == 1
    assert matches[0]["start"] == 16
    assert matches[0]["end"] == 28
    assert matches[0]["reason"] == "Explicit account number label"


def test_account_label_followed_by_number_on_next_line():
    text = "Account Number:\n123456789012"
    matches = find_bank_account_candidates_with_reasons(text)
    assert len(matches) == 1
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"
    assert matches[0]["reason"] == "Multi-line account context"


def test_account_label_within_two_non_empty_lines():
    text = "Account Number:\nPlease verify below\n123456789012"
    matches = find_bank_account_candidates(text)
    assert len(matches) == 1
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"


def test_account_details_heading_followed_by_number():
    text = "Account Details:\n123456789012"
    matches = find_bank_account_candidates_with_reasons(text)
    assert len(matches) == 1
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"
    assert matches[0]["reason"] == "Account details section"


def test_bank_account_details_section_with_multiple_fields():
    text = "Bank Account Details:\nHolder: Preet\nBranch: Surat\n123456789012"
    matches = find_bank_account_candidates_with_reasons(text)
    assert len(matches) == 1
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"
    assert matches[0]["reason"] == "Account details section"


def test_bank_name_at_top_and_labelled_account_section_later():
    text = (
        "Bank Name: HDFC Bank\n"
        "Customer Name: Preet\n"
        "Branch: Surat\n"
        "Issue: Unable to access account\n\n"
        "Account Details:\n"
        "123456789012\n\n"
        "Please help me check my account."
    )
    matches = find_bank_account_candidates(text)
    assert len(matches) == 1
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"


def test_bank_name_at_top_with_reference_number_later_does_not_match():
    text = (
        "Bank Name: HDFC Bank\n"
        "Customer Name: Preet\n"
        "Branch: Surat\n"
        "Issue: Unable to access account\n\n"
        "Reference Number: 123456789012"
    )
    assert find_bank_account_candidates(text) == []


def test_random_12_digit_number_without_context_does_not_match():
    assert find_bank_account_candidates("Order 123456789012 shipped.") == []


def test_reference_number_label_does_not_match_as_bank_account():
    assert find_bank_account_candidates("Reference Number: 123456789012") == []


def test_customer_phone_remains_phone_not_bank_account():
    text = "Customer Phone: 9876543210"
    assert find_bank_account_candidates(text) == []
    result = process_scan(text)
    assert result.detected_types == ["PHONE"]
    assert result.detection_count == 1
    assert result.masked_text == "Customer Phone: [PHONE_1]"


def test_phone_followed_by_account_no_on_same_line_detects_both():
    result = process_scan("Mobile 9876543210, Account No 123456789012.")
    assert result.detected_types == ["PHONE", "BANK_ACCOUNT"]
    assert result.detection_count == 2
    assert result.masked_text == "Mobile [PHONE_1], Account No [BANK_ACCOUNT_1]."


def test_aadhaar_without_account_context_remains_aadhaar():
    text = "Aadhaar: 1234 5678 9012"
    assert find_bank_account_candidates(text) == []
    result = process_scan(text)
    assert result.detected_types == ["AADHAAR"]
    assert result.detection_count == 1


def test_multiple_account_numbers_and_two_sections():
    text = (
        "Account Details:\n123456789012\n\n"
        "Bank Account Details:\n987654321098"
    )
    matches = find_bank_account_candidates(text)
    assert len(matches) == 2
    assert text[matches[0]["start"] : matches[0]["end"]] == "123456789012"
    assert text[matches[1]["start"] : matches[1]["end"]] == "987654321098"


def test_incomplete_and_longer_sequence_rejected_in_multiline():
    assert find_bank_account_candidates("Account Details:\n12345678") == []
    assert find_bank_account_candidates("Account Details:\n12345678901234567890") == []


def test_hinglish_and_hindi_mixed_multiline():
    hinglish = "Mera khata number 123456789012 hai"
    assert len(find_bank_account_candidates(hinglish)) == 1

    hindi_mixed = "मेरा khata number:\n123456789012"
    matches = find_bank_account_candidates(hindi_mixed)
    assert len(matches) == 1
    assert hindi_mixed[matches[0]["start"] : matches[0]["end"]] == "123456789012"
    assert process_scan(hindi_mixed).masked_text == "मेरा khata number:\n[BANK_ACCOUNT_1]"


def test_windows_crlf_line_endings_preserve_exact_positions():
    text = "Bank Name: HDFC Bank\r\nAccount Details:\r\n123456789012\r\nThanks."
    result = process_scan(text)
    assert result.detected_types == ["BANK_ACCOUNT"]
    assert result.detection_count == 1
    assert result.masked_text == "Bank Name: HDFC Bank\r\nAccount Details:\r\n[BANK_ACCOUNT_1]\r\nThanks."


def test_step_7_false_positive_cases():
    assert find_bank_account_candidates("Bank Name: HDFC Bank\nReference Number: 123456789012") == []
    assert find_bank_account_candidates("Customer Phone: 9876543210") == []
    assert len(find_bank_account_candidates("Account Details:\nAccount Number: 123456789012")) == 1
    assert (
        find_bank_account_candidates(
            "Bank Details:\nBranch: Surat\nCustomer: Preet\nReference ID: 123456789012"
        )
        == []
    )


def test_api_multiline_bank_account_and_unrelated_reference():
    multiline_ok = client.post(
        "/v1/scan",
        json={"text": "Bank Name: HDFC Bank\n\nAccount Details:\n123456789012"},
    )
    assert multiline_ok.status_code == 200
    assert multiline_ok.json()["detected_types"] == ["BANK_ACCOUNT"]
    assert multiline_ok.json()["masked_text"] == (
        "Bank Name: HDFC Bank\n\nAccount Details:\n[BANK_ACCOUNT_1]"
    )

    ref_only = client.post(
        "/v1/scan",
        json={"text": "Bank Name: HDFC Bank\nReference Number: 123456789012"},
    )
    assert ref_only.status_code == 200
    assert "BANK_ACCOUNT" not in ref_only.json()["detected_types"]
