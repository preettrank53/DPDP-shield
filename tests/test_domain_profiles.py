from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.scan_service import process_scan

client = TestClient(app)


def test_fintech_domain_detects_indian_pii_and_ifsc():
    text = (
        "My name is Rahul Sharma and I live in Ahmedabad. "
        "Bank: HDFC Bank, IFSC: HDFC0001234, PAN: QWERT1234Z, "
        "Mobile: 9876543210, UPI: preet@okaxis"
    )
    res = process_scan(text, domain="fintech")
    assert res.domain == "fintech"
    for expected in ("PAN", "PHONE", "UPI", "IFSC", "PERSON", "LOCATION"):
        assert expected in res.detected_types
    for secret in ("Rahul Sharma", "Ahmedabad", "HDFC0001234", "QWERT1234Z", "9876543210", "preet@okaxis"):
        assert secret not in res.masked_text


def test_healthcare_domain_detects_patient_and_insurance_ids():
    text = (
        "Patient Name: Rahul Sharma lives in Ahmedabad. "
        "Hospital: City Hospital, Patient ID: MRN123456, "
        "Insurance ID: POL-998877, Phone: 9876543210"
    )
    res = process_scan(text, domain="healthcare")
    assert res.domain == "healthcare"
    for expected in ("PERSON", "LOCATION", "PATIENT_ID", "HEALTH_INSURANCE_ID", "PHONE"):
        assert expected in res.detected_types
    for secret in ("Rahul Sharma", "Ahmedabad", "MRN123456", "POL-998877", "9876543210"):
        assert secret not in res.masked_text


def test_general_support_domain_detects_customer_order_email_and_nlp():
    text = (
        "My name is Rahul Sharma and I live in Mumbai. Email: amit@example.com, "
        "Customer ID: CUST-4567, Order ID: ORD123456, Phone: 9876543210"
    )
    res = process_scan(text, domain="general_support")
    assert res.domain == "general_support"
    for expected in ("PERSON", "LOCATION", "EMAIL", "CUSTOMER_ID", "ORDER_ID", "PHONE"):
        assert expected in res.detected_types
    for secret in ("Rahul Sharma", "Mumbai", "amit@example.com", "CUST-4567", "ORD123456", "9876543210"):
        assert secret not in res.masked_text


def test_domain_isolation_prevents_unrelated_domain_ids():
    hc_text = "Patient ID: MRN123456, Insurance ID: POL998877"
    fintech_res = process_scan(hc_text, domain="fintech")
    assert "PATIENT_ID" not in fintech_res.detected_types
    assert "HEALTH_INSURANCE_ID" not in fintech_res.detected_types

    support_text = "Customer ID: CUST4567, Order ID: ORD123456"
    hc_res = process_scan(support_text, domain="healthcare")
    assert "CUSTOMER_ID" not in hc_res.detected_types
    assert "ORDER_ID" not in hc_res.detected_types


def test_indian_identifiers_remain_active_across_all_domains():
    for domain in ("fintech", "healthcare", "general_support"):
        res = process_scan("PAN: QWERT1234Z, Phone: 9876543210", domain=domain)
        assert "PAN" in res.detected_types
        assert "PHONE" in res.detected_types
        assert "QWERT1234Z" not in res.masked_text
        assert "9876543210" not in res.masked_text


def test_invalid_domain_rejected_in_service_and_api():
    with pytest.raises(ValueError):
        process_scan("Hello", domain="invalid_domain")

    response = client.post(
        "/v1/scan",
        json={"text": "My PAN is QWERT1234Z.", "domain": "invalid_domain"},
    )
    assert response.status_code == 422


def test_api_accepts_domain_and_returns_selected_domain():
    response = client.post(
        "/v1/scan",
        json={
            "text": "Order ID: ORD123456, Email: amit@example.com",
            "domain": "general_support",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["domain"] == "general_support"
    assert "ORDER_ID" in data["detected_types"]
    assert "EMAIL" in data["detected_types"]
    assert "ORD123456" not in data["masked_text"]
    assert "amit@example.com" not in data["masked_text"]
