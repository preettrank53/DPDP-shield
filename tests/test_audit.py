from datetime import datetime
import json
import sqlite3

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.providers.groq_provider import ProviderTimeoutError
from app.security.rate_limiter import gateway_rate_limiter
from app.services.audit_service import AuditLogError, list_audit_events, record_audit_event

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_audit_db(monkeypatch, tmp_path):
    db_file = tmp_path / "test_audit.db"
    monkeypatch.setenv("DPDP_AUDIT_DB_PATH", str(db_file))
    monkeypatch.setenv("DPDP_API_KEY", "test-gateway-key")
    gateway_rate_limiter.max_requests = 30
    gateway_rate_limiter.window_seconds = 60
    gateway_rate_limiter.reset()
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


def test_audit_endpoints_require_valid_api_key():
    resp_missing_get = client.get("/v1/audit")
    assert resp_missing_get.status_code == 401

    resp_bad_get = client.get("/v1/audit", headers={"X-API-Key": "wrong-key"})
    assert resp_bad_get.status_code == 401

    resp_missing_del = client.delete("/v1/audit/req_123")
    assert resp_missing_del.status_code == 401

    resp_bad_del = client.delete("/v1/audit/req_123", headers={"X-API-Key": "wrong-key"})
    assert resp_bad_del.status_code == 401


def test_get_audit_history_empty():
    resp = client.get("/v1/audit", headers={"X-API-Key": "test-gateway-key"})
    assert resp.status_code == 200
    assert resp.json() == {"items": [], "count": 0, "limit": 20, "offset": 0}


def test_get_audit_history_newest_first_and_pagination(monkeypatch):
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _msgs: "Safe guidance.",
    )

    for idx in range(3):
        resp = client.post(
            "/v1/gateway",
            headers={"X-API-Key": "test-gateway-key"},
            json={
                "domain": "fintech",
                "messages": [{"role": "user", "content": f"Message {idx} PAN ABCDE1234F"}],
            },
        )
        assert resp.status_code == 200

    page1 = client.get(
        "/v1/audit?limit=2&offset=0",
        headers={"X-API-Key": "test-gateway-key"},
    )
    assert page1.status_code == 200
    data1 = page1.json()
    assert data1["count"] == 2
    assert data1["limit"] == 2
    assert data1["offset"] == 0
    assert data1["items"][0]["id"] > data1["items"][1]["id"]

    page2 = client.get(
        "/v1/audit?limit=2&offset=2",
        headers={"X-API-Key": "test-gateway-key"},
    )
    assert page2.status_code == 200
    data2 = page2.json()
    assert data2["count"] == 1
    assert data2["items"][0]["id"] < data1["items"][1]["id"]

    serialized = json.dumps(data1) + json.dumps(data2)
    assert "ABCDE1234F" not in serialized
    assert "[PAN_1]" not in serialized
    assert "Safe guidance." not in serialized


def test_get_audit_history_max_page_size():
    ok_resp = client.get("/v1/audit?limit=100", headers={"X-API-Key": "test-gateway-key"})
    assert ok_resp.status_code == 200

    too_large = client.get("/v1/audit?limit=101", headers={"X-API-Key": "test-gateway-key"})
    assert too_large.status_code == 422

    too_small = client.get("/v1/audit?limit=0", headers={"X-API-Key": "test-gateway-key"})
    assert too_small.status_code == 422


def test_delete_audit_record_and_not_found():
    req_id = record_audit_event(
        domain="healthcare",
        provider="groq",
        detection_count=1,
        request_status="success",
    )

    del_resp = client.delete(
        f"/v1/audit/{req_id}",
        headers={"X-API-Key": "test-gateway-key"},
    )
    assert del_resp.status_code == 200
    assert del_resp.json() == {
        "status": "deleted",
        "request_id": req_id,
        "message": "Local audit metadata record deleted.",
    }

    history = client.get("/v1/audit", headers={"X-API-Key": "test-gateway-key"})
    assert history.status_code == 200
    assert history.json()["items"] == []

    missing_resp = client.delete(
        "/v1/audit/req_does_not_exist",
        headers={"X-API-Key": "test-gateway-key"},
    )
    assert missing_resp.status_code == 404
    assert missing_resp.json() == {"detail": "Audit record not found."}
