import json
import sqlite3

from fastapi.testclient import TestClient
import pytest

from app.database.audit_db import init_audit_db
from app.main import app
from app.safety.output_validator import MaskValidationError
from app.security.rate_limiter import gateway_rate_limiter
from app.services.audit_service import list_audit_events
from app.services.scan_service import process_scan

client = TestClient(app)

TEST_API_KEY = "test-response-protection-key"
AUTH_HEADERS = {"X-API-Key": TEST_API_KEY}


@pytest.fixture(autouse=True)
def setup_response_protection(monkeypatch, tmp_path):
    monkeypatch.setenv("DPDP_API_KEY", TEST_API_KEY)
    monkeypatch.setenv("DPDP_AUDIT_DB_PATH", str(tmp_path / "resp_protection.db"))
    gateway_rate_limiter.max_requests = 30
    gateway_rate_limiter.window_seconds = 60
    gateway_rate_limiter.reset()


def test_response_pan_is_masked(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Your recorded PAN is ABCDE1234F.",
    )
    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "fintech", "messages": [{"role": "user", "content": "Check KYC"}]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ai_response"] == "Your recorded PAN is [PAN_1]."
    assert data["request_detection_count"] == 0
    assert data["response_detection_count"] == 1
    assert "ABCDE1234F" not in resp.text


def test_response_phone_is_masked(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Call support at 9876543210 for help.",
    )
    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "fintech", "messages": [{"role": "user", "content": "Need help"}]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ai_response"] == "Call support at [PHONE_1] for help."
    assert data["response_detection_count"] == 1
    assert "9876543210" not in resp.text


def test_response_person_name_is_masked(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "My name is Rahul and I can help you.",
    )
    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "general_support", "messages": [{"role": "user", "content": "Hello"}]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "[PERSON_1]" in data["ai_response"]
    assert data["response_detection_count"] >= 1
    assert "Rahul" not in resp.text


def test_response_multiple_pii_types_are_masked(monkeypatch):
    raw_reply = "My name is Rahul, PAN is ABCDE1234F, and mobile is 9876543210."
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: raw_reply,
    )
    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "fintech", "messages": [{"role": "user", "content": "Check details"}]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "[PERSON_1]" in data["ai_response"]
    assert "[PAN_1]" in data["ai_response"]
    assert "[PHONE_1]" in data["ai_response"]
    assert data["response_detection_count"] == 3
    for secret in ("Rahul", "ABCDE1234F", "9876543210"):
        assert secret not in resp.text

    events = list_audit_events()
    assert len(events) == 1
    assert events[0]["response_detection_count"] == 3
    serialized_audit = json.dumps(events[0])
    for secret in ("Rahul", "ABCDE1234F", "9876543210", raw_reply, "[PAN_1]"):
        assert secret not in serialized_audit


def test_response_without_pii_remains_unchanged(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Please visit your nearest branch with valid ID proof.",
    )
    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "fintech", "messages": [{"role": "user", "content": "How to update KYC?"}]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ai_response"] == "Please visit your nearest branch with valid ID proof."
    assert data["response_detection_count"] == 0


def test_healthcare_domain_response_detection(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Patient name: Priya Sharma, phone: 9876543210, lives in Ahmedabad.",
    )
    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "healthcare", "messages": [{"role": "user", "content": "Check appointment"}]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "9876543210" not in data["ai_response"]
    assert "Priya Sharma" not in data["ai_response"]
    assert data["response_detection_count"] >= 2


def test_response_safety_validation_failure_fails_closed(monkeypatch):
    raw_secret_reply = "Leaked PAN ABCDE1234F in response."
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: raw_secret_reply,
    )

    real_process_scan = process_scan
    call_count = 0

    def fail_on_response_scan(text: str, domain: str = "fintech"):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise MaskValidationError("Simulated response leak")
        return real_process_scan(text, domain=domain)

    monkeypatch.setattr("app.services.gateway_service.process_scan", fail_on_response_scan)

    resp = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"domain": "fintech", "messages": [{"role": "user", "content": "Hello"}]},
    )
    assert resp.status_code == 500
    assert resp.json() == {"detail": "Unable to safely process gateway request."}
    assert "ABCDE1234F" not in resp.text
    assert raw_secret_reply not in resp.text

    events = list_audit_events()
    assert len(events) == 1
    assert events[0]["request_status"] == "failed"
    assert events[0]["error_category"] == "safety_validation_error"
    assert "ABCDE1234F" not in json.dumps(events[0])


def test_sqlite_migration_adds_response_detection_count_preserving_rows(tmp_path):
    legacy_db = tmp_path / "legacy_audit.db"
    with sqlite3.connect(str(legacy_db)) as conn:
        conn.execute(
            """
            CREATE TABLE audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL UNIQUE,
                domain TEXT NOT NULL,
                provider TEXT NOT NULL,
                detection_count INTEGER NOT NULL,
                request_status TEXT NOT NULL,
                error_category TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO audit_events (
                request_id, domain, provider, detection_count,
                request_status, error_category, created_at
            ) VALUES ('req_legacy01', 'fintech', 'groq', 2, 'success', NULL, '2026-12-28T00:00:00+00:00')
            """
        )
        conn.commit()

    init_audit_db(legacy_db)
    events = list_audit_events(db_path=legacy_db)
    assert len(events) == 1
    assert events[0]["request_id"] == "req_legacy01"
    assert events[0]["response_detection_count"] == 0
