from uuid import UUID

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_scan_valid_text():
    payload = {"text": "My PAN number is AAAAA1234A"}
    response = client.post("/v1/scan", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert UUID(data["request_id"])
    assert data["status"] == "received"
    assert data["original_length"] == len(payload["text"])
    assert data["message"] == "Input validated and accepted for scanning."


def test_scan_empty_text():
    response = client.post("/v1/scan", json={"text": ""})
    assert response.status_code == 422


def test_scan_whitespace_only_text():
    response = client.post("/v1/scan", json={"text": "     "})
    assert response.status_code == 422


def test_scan_missing_text_field():
    response = client.post("/v1/scan", json={})
    assert response.status_code == 422


def test_scan_number_instead_of_string():
    response = client.post("/v1/scan", json={"text": 12345})
    assert response.status_code == 422


def test_scan_exceeds_max_length():
    response = client.post("/v1/scan", json={"text": "a" * 10001})
    assert response.status_code == 422


def test_scan_response_does_not_contain_original_text():
    secret_input = "Mera PAN AAAAA1234A hai aur mobile 9876543210 hai"
    response = client.post("/v1/scan", json={"text": secret_input})

    assert response.status_code == 200
    raw_response_body = response.text
    assert secret_input not in raw_response_body
    assert "AAAAA1234A" not in raw_response_body
    assert "9876543210" not in raw_response_body


def test_scan_reports_single_pan_detection():
    response = client.post("/v1/scan", json={"text": "My PAN number is QWERT1234Z"})

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN"]
    assert data["detection_count"] == 1
    assert "QWERT1234Z" not in response.text


def test_scan_reports_multiple_pan_detections():
    response = client.post(
        "/v1/scan",
        json={"text": "First QWERT1234Z and second ASDFG5678H"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN"]
    assert data["detection_count"] == 2
    assert "QWERT1234Z" not in response.text
    assert "ASDFG5678H" not in response.text


def test_scan_reports_zero_detections_when_no_pan():
    response = client.post("/v1/scan", json={"text": "Bhai kal college aana hai"})

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == []
    assert data["detection_count"] == 0


def test_scan_reports_aadhaar_detection():
    response = client.post("/v1/scan", json={"text": "My Aadhaar is 1234 5678 9012"})

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["AADHAAR"]
    assert data["detection_count"] == 1
    assert "1234 5678 9012" not in response.text


def test_scan_reports_phone_detection():
    response = client.post("/v1/scan", json={"text": "Call +91 98765 43210"})

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PHONE"]
    assert data["detection_count"] == 1
    assert "98765" not in response.text


def test_scan_reports_pan_and_aadhaar_together():
    response = client.post(
        "/v1/scan",
        json={"text": "PAN QWERT1234Z and Aadhaar 123456789012"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "AADHAAR"]
    assert data["detection_count"] == 2
    assert "QWERT1234Z" not in response.text
    assert "123456789012" not in response.text


def test_scan_reports_pan_and_phone_together():
    response = client.post(
        "/v1/scan",
        json={"text": "My PAN is QWERT1234Z and my phone is 9876543210"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "PHONE"]
    assert data["detection_count"] == 2
    assert "QWERT1234Z" not in response.text
    assert "9876543210" not in response.text


def test_scan_reports_all_three_types_together():
    response = client.post(
        "/v1/scan",
        json={"text": "PAN QWERT1234Z, Aadhaar 1234-5678-9012, Phone 09876543210"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "AADHAAR", "PHONE"]
    assert data["detection_count"] == 3
    assert "QWERT1234Z" not in response.text
    assert "1234-5678-9012" not in response.text
    assert "09876543210" not in response.text


def test_scan_reports_upi_detection():
    response = client.post("/v1/scan", json={"text": "My UPI is preet@okaxis"})

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["UPI"]
    assert data["detection_count"] == 1
    assert "preet@okaxis" not in response.text


def test_scan_reports_bank_account_detection():
    response = client.post(
        "/v1/scan",
        json={"text": "My bank account number is 123456789012"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["BANK_ACCOUNT"]
    assert data["detection_count"] == 1
    assert "123456789012" not in response.text


def test_scan_reports_pan_and_upi_together():
    response = client.post(
        "/v1/scan",
        json={"text": "My PAN is QWERT1234Z and my UPI is preet@okaxis"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "UPI"]
    assert data["detection_count"] == 2
    assert "QWERT1234Z" not in response.text
    assert "preet@okaxis" not in response.text


def test_scan_reports_bank_account_and_phone_together():
    response = client.post(
        "/v1/scan",
        json={"text": "Call 9876543210 for a/c 12345678901234"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PHONE", "BANK_ACCOUNT"]
    assert data["detection_count"] == 2
    assert "9876543210" not in response.text
    assert "12345678901234" not in response.text


def test_scan_reports_all_five_types_together():
    response = client.post(
        "/v1/scan",
        json={
            "text": (
                "PAN QWERT1234Z, Aadhaar 1234 5678 9012, Phone +91 98765 43210, "
                "UPI preet@okaxis, account no 12345678901234"
            )
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "AADHAAR", "PHONE", "UPI", "BANK_ACCOUNT"]
    assert data["detection_count"] == 5
    assert "QWERT1234Z" not in response.text
    assert "1234 5678 9012" not in response.text
    assert "98765" not in response.text
    assert "preet@okaxis" not in response.text
    assert "12345678901234" not in response.text


def test_scan_api_deduplicates_bank_account_and_aadhaar_overlap():
    response = client.post(
        "/v1/scan",
        json={"text": "My bank account number is 123456789012"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["BANK_ACCOUNT"]
    assert data["detection_count"] == 1
    assert "123456789012" not in response.text


def test_scan_api_counts_multiple_of_same_type_but_lists_type_once():
    response = client.post(
        "/v1/scan",
        json={"text": "PAN QWERT1234Z and second PAN ABCDE1234F, phone 9876543210"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["detected_types"] == ["PAN", "PHONE"]
    assert data["detection_count"] == 3
    assert "QWERT1234Z" not in response.text
    assert "ABCDE1234F" not in response.text
    assert "9876543210" not in response.text


def test_scan_api_masks_pan():
    response = client.post("/v1/scan", json={"text": "My PAN is QWERT1234Z."})
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == "My PAN is [PAN_1]."
    assert "QWERT1234Z" not in response.text


def test_scan_api_masks_aadhaar():
    response = client.post("/v1/scan", json={"text": "My Aadhaar is 1234 5678 9012."})
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == "My Aadhaar is [AADHAAR_1]."
    assert "1234 5678 9012" not in response.text


def test_scan_api_masks_phone():
    response = client.post("/v1/scan", json={"text": "Call +91 98765 43210."})
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == "Call [PHONE_1]."
    assert "98765" not in response.text


def test_scan_api_masks_upi():
    response = client.post("/v1/scan", json={"text": "UPI is preet@okaxis."})
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == "UPI is [UPI_1]."
    assert "preet@okaxis" not in response.text


def test_scan_api_masks_bank_account():
    response = client.post(
        "/v1/scan",
        json={"text": "My bank account number is 123456789012."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == "My bank account number is [BANK_ACCOUNT_1]."
    assert "123456789012" not in response.text


def test_scan_api_masks_all_five_types_in_one_message():
    response = client.post(
        "/v1/scan",
        json={
            "text": (
                "My PAN is QWERT1234Z, Aadhaar is 1234 5678 9012, phone is 9876543210, "
                "UPI is preet@okaxis and bank account is 12345678901."
            )
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == (
        "My PAN is [PAN_1], Aadhaar is [AADHAAR_1], phone is [PHONE_1], "
        "UPI is [UPI_1] and bank account is [BANK_ACCOUNT_1]."
    )
    assert "QWERT1234Z" not in response.text
    assert "1234 5678 9012" not in response.text
    assert "9876543210" not in response.text
    assert "preet@okaxis" not in response.text
    assert "12345678901" not in response.text


def test_scan_api_masks_multiple_values_with_separate_placeholders():
    response = client.post(
        "/v1/scan",
        json={"text": "First PAN QWERT1234Z, second PAN ABCDE1234F, phone 9876543210."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["masked_text"] == "First PAN [PAN_1], second PAN [PAN_2], phone [PHONE_1]."
    assert "QWERT1234Z" not in response.text
    assert "ABCDE1234F" not in response.text
    assert "9876543210" not in response.text


def test_scan_api_leaves_ordinary_text_unchanged():
    text = "Hello, how are you? I need help with my account."
    response = client.post("/v1/scan", json={"text": text})
    assert response.status_code == 200
    assert response.json()["masked_text"] == text


def test_scan_api_returns_generic_error_when_safety_validation_fails(monkeypatch):
    def fail_validation(_original_text: str, _detections: list, _masked_text: str) -> None:
        from app.safety.output_validator import MaskValidationError

        raise MaskValidationError("Simulated safety failure")

    monkeypatch.setattr("app.services.scan_service.validate_masked_output", fail_validation)
    secret_text = "My PAN is QWERT1234Z and phone is 9876543210."
    response = client.post("/v1/scan", json={"text": secret_text})

    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to safely process request."}
    assert secret_text not in response.text
    assert "QWERT1234Z" not in response.text
    assert "9876543210" not in response.text
    assert "Simulated safety failure" not in response.text


def test_scan_api_aadhaar_classification_examples():
    # Example A: context-supported Aadhaar
    res_a = client.post("/v1/scan", json={"text": "My Aadhaar number is 123456789012."})
    assert res_a.status_code == 200
    data_a = res_a.json()
    assert data_a["detected_types"] == ["AADHAAR"]
    assert data_a["masked_text"] == "My Aadhaar number is [AADHAAR_1]."
    assert data_a["detections"][0]["confidence"] == "context_supported"
    assert data_a["detections"][0]["placeholder"] == "[AADHAAR_1]"

    # Example B: reference number is not treated as Aadhaar
    res_b = client.post("/v1/scan", json={"text": "Reference Number: 123456789012"})
    assert res_b.status_code == 200
    data_b = res_b.json()
    assert data_b["detected_types"] == []
    assert data_b["detection_count"] == 0
    assert data_b["masked_text"] == "Reference Number: 123456789012"

    # Example C: ambiguous 12-digit number needs review but is still masked
    res_c = client.post("/v1/scan", json={"text": "My number is 123456789012."})
    assert res_c.status_code == 200
    data_c = res_c.json()
    assert data_c["detected_types"] == ["POSSIBLE_AADHAAR"]
    assert data_c["masked_text"] == "My number is [POSSIBLE_AADHAAR_1]."
    assert data_c["detections"][0]["confidence"] == "needs_review"
    assert data_c["detections"][0]["placeholder"] == "[POSSIBLE_AADHAAR_1]"
    assert "123456789012" not in res_c.text

    # Example D: bank account priority
    res_d = client.post("/v1/scan", json={"text": "Bank Account Number: 123456789012"})
    assert res_d.status_code == 200
    assert res_d.json()["detected_types"] == ["BANK_ACCOUNT"]

    # Example E: 91-prefixed phone priority
    res_e = client.post("/v1/scan", json={"text": "Phone: 919876543210"})
    assert res_e.status_code == 200
    assert res_e.json()["detected_types"] == ["PHONE"]
