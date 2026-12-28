from datetime import datetime
import json
import sqlite3

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.providers.groq_provider import ProviderTimeoutError
from app.services.audit_service import AuditLogError, list_audit_events, record_audit_event

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_audit_db(monkeypatch, tmp_path):
    db_file = tmp_path / "test_audit.db"
    monkeypatch.setenv("DPDP_AUDIT_DB_PATH", str(db_file))
    monkeypatch.setenv("DPDP_API_KEY", "test-gateway-key")
    return db_file


def test_successful_gateway_request_creates_metadata_only_audit_record(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Here is safe AI guidance.",
    )

    secret_pan = "ABCDE1234F"
    secret_name = "Rahul"
    raw_msg = f"My name is {secret_name} and my PAN is {secret_pan}"

    resp = client.post(
        "/v1/gateway",
        headers={"X-API-Key": "test-gateway-key"},
        json={"domain": "fintech", "messages": [{"role": "user", "content": raw_msg}]},
    )
    assert resp.status_code == 200

    events = list_audit_events()
    assert len(events) == 1
    evt = events[0]

    assert evt["request_id"].startswith("req_")
    assert evt["domain"] == "fintech"
    assert evt["provider"] == "groq"
    assert evt["detection_count"] == 2
    assert evt["request_status"] == "success"
    assert evt["error_category"] is None

    parsed_ts = datetime.fromisoformat(evt["created_at"])
    assert parsed_ts.utcoffset().total_seconds() == 0

    serialized = json.dumps(evt)
    for forbidden in (
        raw_msg,
        secret_name,
        secret_pan,
        "[PERSON_1]",
        "[PAN_1]",
        "Here is safe AI guidance.",
        "test-gateway-key",
    ):
        assert forbidden not in serialized


def test_failed_provider_request_creates_failed_audit_record(monkeypatch):
    def timeout_provider(_msgs):
        raise ProviderTimeoutError("Timed out")

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", timeout_provider)

    resp = client.post(
        "/v1/gateway",
        headers={"X-API-Key": "test-gateway-key"},
        json={"domain": "fintech", "messages": [{"role": "user", "content": "My PAN is ABCDE1234F"}]},
    )
    assert resp.status_code == 504

    events = list_audit_events()
    assert len(events) == 1
    evt = events[0]
    assert evt["request_status"] == "failed"
    assert evt["error_category"] == "provider_timeout"
    assert evt["detection_count"] == 1
    assert "ABCDE1234F" not in json.dumps(evt)


def test_unique_request_ids_and_parameterized_queries(isolated_audit_db):
    id1 = record_audit_event(
        domain="fintech",
        provider="groq",
        detection_count=1,
        request_status="success",
    )
    # Attempt SQL injection payload in domain field; parameterized SQL stores it safely as text
    id2 = record_audit_event(
        domain="fintech'); DROP TABLE audit_events; --",
        provider="groq",
        detection_count=0,
        request_status="failed",
        error_category="provider_server_error",
    )
    assert id1 != id2
    events = list_audit_events()
    assert len(events) == 2


def test_database_error_does_not_expose_raw_sqlite_details(monkeypatch):
    def broken_conn(_db_path=None):
        raise sqlite3.OperationalError("secret internal sqlite path failure")

    monkeypatch.setattr("app.services.audit_service.init_audit_db", broken_conn)

    with pytest.raises(AuditLogError) as exc_info:
        record_audit_event(
            domain="fintech",
            provider="groq",
            detection_count=0,
            request_status="success",
        )
    assert "sqlite" not in str(exc_info.value).lower()

    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Reply",
    )
    resp = client.post(
        "/v1/gateway",
        headers={"X-API-Key": "test-gateway-key"},
        json={"messages": [{"role": "user", "content": "My PAN is ABCDE1234F"}]},
    )
    assert resp.status_code == 500
    assert resp.json() == {"detail": "Unable to record audit event safely."}
    assert "ABCDE1234F" not in resp.text
    assert "sqlite" not in resp.text.lower()
