import json

from fastapi.testclient import TestClient

from app.main import app
from app.services.scan_service import process_scan

client = TestClient(app)


def test_a_multiple_labelled_fields():
    text = (
        "Customer: Preet\n"
        "PAN:\nQWERT1234Z\n"
        "Mobile:\n9876543210\n"
        "UPI ID:\npreet@okaxis"
    )
    res = process_scan(text)
    by_type = {d.entity_type: d for d in res.detections}

    assert set(by_type.keys()) == {"PAN", "PHONE", "UPI"}
    assert by_type["PAN"].confidence == "context_supported"
    assert by_type["PHONE"].confidence == "context_supported"
    assert by_type["UPI"].confidence == "context_supported"
    assert res.masked_text == (
        "Customer: Preet\nPAN:\n[PAN_1]\nMobile:\n[PHONE_1]\nUPI ID:\n[UPI_1]"
    )


def test_b_bank_name_does_not_contaminate_reference_number():
    text = "Bank Name: HDFC Bank\nCustomer: Preet\nReference Number:\n123456789012"
    res = process_scan(text)
    assert "BANK_ACCOUNT" not in res.detected_types
    assert "AADHAAR" not in res.detected_types
    assert res.detection_count == 0
    assert res.masked_text == text


def test_c_account_section_with_bank_name():
    text = "Bank Name: HDFC Bank\nCustomer: Preet\nAccount Details:\n123456789012"
    res = process_scan(text)
    assert res.detected_types == ["BANK_ACCOUNT"]
    assert res.detection_count == 1
    assert res.detections[0].confidence == "context_supported"
    assert res.detections[0].reason == "Account details section"
    assert res.masked_text == "Bank Name: HDFC Bank\nCustomer: Preet\nAccount Details:\n[BANK_ACCOUNT_1]"


def test_d_unlabelled_pan_format_match():
    res = process_scan("Please check QWERT1234Z.")
    assert res.detected_types == ["PAN"]
    assert res.detections[0].confidence == "format_match"
    assert res.detections[0].placeholder == "[PAN_1]"
    assert res.masked_text == "Please check [PAN_1]."


def test_e_unlabelled_phone_format_match():
    res = process_scan("Please contact 9876543210.")
    assert res.detected_types == ["PHONE"]
    assert res.detections[0].confidence == "format_match"
    assert res.detections[0].placeholder == "[PHONE_1]"
    assert res.masked_text == "Please contact [PHONE_1]."


def test_f_labelled_aadhaar_multiline():
    res = process_scan("Aadhaar Number:\n123456789012")
    assert res.detected_types == ["AADHAAR"]
    assert res.detections[0].confidence == "context_supported"
    assert res.masked_text == "Aadhaar Number:\n[AADHAAR_1]"


def test_g_ambiguous_12_digit_candidate():
    res = process_scan("My number is 123456789012.")
    assert res.detected_types == ["POSSIBLE_AADHAAR"]
    assert res.detections[0].confidence == "needs_review"
    assert res.masked_text == "My number is [POSSIBLE_AADHAAR_1]."


def test_h_phone_and_bank_account_together_without_overlap():
    res = process_scan("Mobile: 9876543210\nAccount Number: 123456789012")
    assert res.detected_types == ["PHONE", "BANK_ACCOUNT"]
    assert res.detection_count == 2
    by_type = {d.entity_type: d for d in res.detections}
    assert by_type["PHONE"].confidence == "context_supported"
    assert by_type["BANK_ACCOUNT"].confidence == "context_supported"
    assert res.masked_text == "Mobile: [PHONE_1]\nAccount Number: [BANK_ACCOUNT_1]"


def test_i_upi_with_ordinary_email():
    res = process_scan("UPI: preet@okaxis\nEmail: preet@gmail.com")
    assert res.detected_types == ["UPI", "EMAIL"]
    assert res.detection_count == 2
    assert res.detections[0].confidence == "context_supported"
    assert res.masked_text == "UPI: [UPI_1]\nEmail: [EMAIL_1]"


def test_j_context_stops_at_new_field():
    text = "PAN:\nQWERT1234Z\n\nReference Number:\n123456789012"
    res = process_scan(text)
    assert res.detected_types == ["PAN"]
    assert res.detection_count == 1
    assert res.detections[0].confidence == "context_supported"
    assert res.masked_text == "PAN:\n[PAN_1]\n\nReference Number:\n123456789012"


def test_five_plus_line_multiline_with_crlf_and_api_explanations():
    text = (
        "Bank Name: HDFC Bank\r\n"
        "Customer Name: Preet\r\n"
        "Branch: Surat\r\n"
        "Issue: Unable to access my account\r\n\r\n"
        "PAN Details:\r\nQWERT1234Z\r\n\r\n"
        "Mobile Details:\r\n9876543210\r\n\r\n"
        "UPI Details:\r\npreet@okaxis\r\n\r\n"
        "Account Details:\r\n123456789012"
    )
    response = client.post("/v1/scan", json={"text": text})
    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "PHONE", "UPI", "BANK_ACCOUNT", "PERSON", "LOCATION"]
    assert data["detection_count"] == 6
    assert all(
        d["confidence"] in {"context_supported", "nlp_model"} for d in data["detections"]
    )
    serialized = json.dumps(data["detections"])
    for secret in ("QWERT1234Z", "9876543210", "preet@okaxis", "123456789012"):
        assert secret not in serialized
        assert secret not in data["masked_text"]
