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
