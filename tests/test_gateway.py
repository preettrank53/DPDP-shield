from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.providers.groq_provider import (
    ProviderAuthError,
    ProviderConfigError,
    ProviderServerError,
    ProviderTimeoutError,
    generate_groq_response,
)
from app.safety.output_validator import MaskValidationError
from app.schemas.gateway import GatewayMessage
from app.security.rate_limiter import gateway_rate_limiter

client = TestClient(app)

TEST_API_KEY = "test-gateway-secret-key"
AUTH_HEADERS = {"X-API-Key": TEST_API_KEY}


@pytest.fixture(autouse=True)
def configure_gateway_security(monkeypatch, tmp_path):
    monkeypatch.setenv("DPDP_API_KEY", TEST_API_KEY)
    monkeypatch.setenv("DPDP_AUDIT_DB_PATH", str(tmp_path / "gateway_test_audit.db"))
    gateway_rate_limiter.max_requests = 30
    gateway_rate_limiter.window_seconds = 60
    gateway_rate_limiter.reset()

    # Default mock so pytest never requires a live Groq API key
    monkeypatch.setattr(
        "app.services.gateway_service.generate_groq_response",
        lambda _masked_messages: "Mocked Groq reply.",
    )


def test_gateway_missing_api_key_returns_401():
    response = client.post(
        "/v1/gateway",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing API key."}
    assert TEST_API_KEY not in response.text


def test_gateway_incorrect_api_key_returns_401():
    response = client.post(
        "/v1/gateway",
        headers={"X-API-Key": "wrong-key"},
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing API key."}
    assert TEST_API_KEY not in response.text


def test_gateway_fails_closed_when_api_key_not_configured(monkeypatch):
    monkeypatch.delenv("DPDP_API_KEY", raising=False)
    response = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert response.status_code == 503


def test_gateway_rate_limit_blocks_excessive_requests():
    gateway_rate_limiter.max_requests = 2
    gateway_rate_limiter.window_seconds = 60
    gateway_rate_limiter.reset()

    payload = {"messages": [{"role": "user", "content": "Hello"}]}
    assert client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload).status_code == 200
    assert client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload).status_code == 200

    blocked = client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload)
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "Rate limit exceeded. Please try again later."}


def test_gateway_rejects_oversized_request():
    huge_payload = {"messages": [{"role": "user", "content": "a" * 9000} for _ in range(8)]}
    response = client.post("/v1/gateway", headers=AUTH_HEADERS, json=huge_payload)
    assert response.status_code == 413
    assert response.json() == {"detail": "Request payload too large."}


def test_gateway_single_message_masks_person_and_pan_and_returns_ai_response(monkeypatch):
    sent_to_provider: list[list[GatewayMessage]] = []

    def spy_provider(masked_messages: list[GatewayMessage]) -> str:
        sent_to_provider.append(masked_messages)
        return "I can help with your PAN question."

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", spy_provider)

    response = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={
            "domain": "fintech",
            "messages": [
                {"role": "user", "content": "My name is Rahul and my PAN is ABCDE1234F"}
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["domain"] == "fintech"
    assert data["provider_status"] == "connected"
    assert data["total_detections"] == 2
    assert data["ai_response"] == "I can help with your PAN question."
    assert data["masked_messages"] == [
        {"role": "user", "content": "My name is [PERSON_1] and my PAN is [PAN_1]"}
    ]

    assert len(sent_to_provider) == 1
    assert sent_to_provider[0][0].content == "My name is [PERSON_1] and my PAN is [PAN_1]"
    assert "Rahul" not in sent_to_provider[0][0].content
    assert "ABCDE1234F" not in sent_to_provider[0][0].content
    assert "Rahul" not in response.text
    assert "ABCDE1234F" not in response.text


def test_gateway_scans_and_masks_older_and_latest_messages_before_provider(monkeypatch):
    sent_to_provider: list[list[GatewayMessage]] = []

    def spy_provider(masked_messages: list[GatewayMessage]) -> str:
        sent_to_provider.append(masked_messages)
        return "Thanks, I received your masked details."

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", spy_provider)

    response = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={
            "domain": "fintech",
            "messages": [
                {"role": "system", "content": "You are a helpful banking assistant."},
                {"role": "user", "content": "My PAN is ABCDE1234F."},
                {"role": "assistant", "content": "Please share your mobile number."},
                {"role": "user", "content": "My phone is 9876543210."},
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_detections"] == 2
    assert data["masked_messages"][1]["content"] == "My PAN is [PAN_1]."
    assert data["masked_messages"][3]["content"] == "My phone is [PHONE_1]."

    forwarded_texts = [m.content for m in sent_to_provider[0]]
    assert forwarded_texts == [
        "You are a helpful banking assistant.",
        "My PAN is [PAN_1].",
        "Please share your mobile number.",
        "My phone is [PHONE_1].",
    ]
    assert "ABCDE1234F" not in response.text
    assert "9876543210" not in response.text


def test_gateway_supports_healthcare_and_general_support_domains():
    hc = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={
            "domain": "healthcare",
            "messages": [{"role": "user", "content": "Patient ID: MRN123456, Phone: 9876543210"}],
        },
    )
    assert hc.status_code == 200
    assert hc.json()["domain"] == "healthcare"
    assert hc.json()["total_detections"] == 2
    assert "MRN123456" not in hc.text

    gs = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={
            "domain": "general_support",
            "messages": [{"role": "user", "content": "Order ID: ORD123456, Email: amit@example.com"}],
        },
    )
    assert gs.status_code == 200
    assert gs.json()["domain"] == "general_support"
    assert gs.json()["total_detections"] == 2
    assert "ORD123456" not in gs.text
    assert "amit@example.com" not in gs.text


def test_gateway_no_pii_present():
    response = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"messages": [{"role": "user", "content": "What are your branch timings?"}]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_detections"] == 0
    assert data["provider_status"] == "connected"
    assert data["ai_response"] == "Mocked Groq reply."
    assert data["masked_messages"] == [
        {"role": "user", "content": "What are your branch timings?"}
    ]


def test_gateway_multiple_pii_types_in_one_message():
    response = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={
            "domain": "fintech",
            "messages": [
                {
                    "role": "user",
                    "content": "PAN QWERT1234Z, Aadhaar 1234 5678 9012, Phone 9876543210, UPI preet@okaxis",
                }
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_detections"] == 4
    for secret in ("QWERT1234Z", "1234 5678 9012", "9876543210", "preet@okaxis"):
        assert secret not in response.text


def test_gateway_rejects_empty_unsupported_and_malformed_payloads():
    assert (
        client.post("/v1/gateway", headers=AUTH_HEADERS, json={"messages": []}).status_code == 422
    )
    assert (
        client.post(
            "/v1/gateway",
            headers=AUTH_HEADERS,
            json={"messages": [{"role": "user", "content": "   "}]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/v1/gateway",
            headers=AUTH_HEADERS,
            json={"messages": [{"role": "tool", "content": "hello"}]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/v1/gateway",
            headers=AUTH_HEADERS,
            json={"messages": [{"role": "user", "content": [{"type": "text", "text": "hi"}]}]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/v1/gateway",
            headers=AUTH_HEADERS,
            json={
                "messages": [
                    {"role": "user", "content": "hello", "attachments": ["file.pdf"]}
                ]
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/v1/gateway",
            headers=AUTH_HEADERS,
            json={"domain": "unknown", "messages": [{"role": "user", "content": "hello"}]},
        ).status_code
        == 422
    )
    too_many = [{"role": "user", "content": "hi"} for _ in range(51)]
    assert (
        client.post("/v1/gateway", headers=AUTH_HEADERS, json={"messages": too_many}).status_code
        == 422
    )


def test_gateway_fails_closed_on_safety_validation_error(monkeypatch):
    def fail_validation(_orig, _dets, _masked):
        raise MaskValidationError("Simulated failure")

    called = False

    def spy_provider(_msgs):
        nonlocal called
        called = True
        return "Should not run"

    monkeypatch.setattr("app.services.scan_service.validate_masked_output", fail_validation)
    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", spy_provider)

    secret = "My PAN is ABCDE1234F"
    response = client.post(
        "/v1/gateway",
        headers=AUTH_HEADERS,
        json={"messages": [{"role": "user", "content": secret}]},
    )
    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to safely process gateway request."}
    assert called is False
    assert "ABCDE1234F" not in response.text
    assert secret not in response.text


def test_groq_provider_missing_api_key_raises_config_error(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ProviderConfigError):
        generate_groq_response([GatewayMessage(role="user", content="Hello")])


def test_gateway_handles_provider_errors_safely(monkeypatch):
    secret = "My PAN is ABCDE1234F"
    payload = {"messages": [{"role": "user", "content": secret}]}

    def raise_timeout(_msgs):
        raise ProviderTimeoutError("AI provider request timed out.")

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", raise_timeout)
    t_resp = client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload)
    assert t_resp.status_code == 504
    assert "ABCDE1234F" not in t_resp.text

    def raise_auth(_msgs):
        raise ProviderAuthError("AI provider authentication failed.")

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", raise_auth)
    a_resp = client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload)
    assert a_resp.status_code == 502
    assert "ABCDE1234F" not in a_resp.text

    def raise_server(_msgs):
        raise ProviderServerError("AI provider is currently unavailable.")

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", raise_server)
    s_resp = client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload)
    assert s_resp.status_code == 502
    assert "ABCDE1234F" not in s_resp.text

    def raise_config(_msgs):
        raise ProviderConfigError("AI provider API key is not configured.")

    monkeypatch.setattr("app.services.gateway_service.generate_groq_response", raise_config)
    c_resp = client.post("/v1/gateway", headers=AUTH_HEADERS, json=payload)
    assert c_resp.status_code == 503
    assert "ABCDE1234F" not in c_resp.text
