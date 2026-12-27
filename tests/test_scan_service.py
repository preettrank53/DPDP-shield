from uuid import UUID

from app.schemas.scan import ScanResponse
from app.services.scan_service import process_scan


def test_process_scan_valid_text():
    text = "My PAN number is AAAAA1234A"
    result = process_scan(text)

    assert isinstance(result, ScanResponse)
    assert result.message == "Input validated and accepted for scanning."


def test_process_scan_returns_valid_uuid_request_id():
    result = process_scan("Check my UPI rahul@upi")
    assert UUID(result.request_id)


def test_process_scan_returns_correct_length():
    text = "Mera account number check karna hai"
    result = process_scan(text)
    assert result.original_length == len(text)


def test_process_scan_returns_expected_status():
    result = process_scan("Hello DPDP Shield")
    assert result.status == "received"


def test_process_scan_does_not_return_original_text():
    secret_text = "Mera PAN AAAAA1234A hai aur mobile 9876543210 hai"
    result = process_scan(secret_text)
    serialized = result.model_dump_json()

    assert secret_text not in serialized
    assert "AAAAA1234A" not in serialized
    assert "9876543210" not in serialized


def test_process_scan_generates_unique_request_ids():
    first = process_scan("First request")
    second = process_scan("Second request")

    assert first.request_id != second.request_id
