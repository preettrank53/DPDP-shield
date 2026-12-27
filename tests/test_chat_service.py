import json

import pytest

from app.providers.mock_provider import MockAIProvider
from app.safety.output_validator import MaskValidationError
from app.services.chat_service import process_chat


def test_chat_masks_pan_before_reaching_provider():
    provider = MockAIProvider()
    result = process_chat("My PAN is QWERT1234Z.", provider)

    assert len(provider.received_messages) == 1
    assert provider.received_messages[0] == "My PAN is [PAN_1]."
    assert "QWERT1234Z" not in provider.received_messages[0]
    assert result["masked_text"] == "My PAN is [PAN_1]."
    assert result["ai_response"] == "I received your message. How can I help you?"


def test_chat_masks_all_five_pii_types_before_provider():
    provider = MockAIProvider()
    original = (
        "My PAN is QWERT1234Z, Aadhaar is 1234 5678 9012, phone is 9876543210, "
        "UPI is preet@okaxis and bank account is 12345678901."
    )
    result = process_chat(original, provider)

    assert len(provider.received_messages) == 1
    sent_to_provider = provider.received_messages[0]

    assert sent_to_provider == (
        "My PAN is [PAN_1], Aadhaar is [AADHAAR_1], phone is [PHONE_1], "
        "UPI is [UPI_1] and bank account is [BANK_ACCOUNT_1]."
    )
    for secret in ("QWERT1234Z", "1234 5678 9012", "9876543210", "preet@okaxis", "12345678901"):
        assert secret not in sent_to_provider
        assert secret not in json.dumps(result)


def test_chat_sends_normal_message_without_pii_to_provider():
    provider = MockAIProvider()
    message = "Hello, how can I check my account balance?"
    result = process_chat(message, provider)

    assert provider.received_messages == [message]
    assert result["detected_types"] == []
    assert result["detection_count"] == 0
    assert result["masked_text"] == message
    assert result["ai_response"] == "I received your message. How can I help you?"


def test_chat_never_calls_provider_when_safety_validation_fails(monkeypatch):
    def fail_validation(_original_text: str, _detections: list, _masked_text: str) -> None:
        raise MaskValidationError("Simulated validation failure")

    monkeypatch.setattr("app.services.scan_service.validate_masked_output", fail_validation)
    provider = MockAIProvider()

    with pytest.raises(MaskValidationError):
        process_chat("My PAN is QWERT1234Z.", provider)

    assert provider.received_messages == []


def test_chat_never_calls_provider_when_masking_fails(monkeypatch):
    def broken_detector(_text: str) -> list[dict[str, int | str]]:
        return [{"entity_type": "PAN", "start": 0, "end": 9999}]

    monkeypatch.setattr("app.services.scan_service.find_pan_candidates", broken_detector)
    provider = MockAIProvider()

    with pytest.raises(MaskValidationError):
        process_chat("My PAN is QWERT1234Z.", provider)

    assert provider.received_messages == []


def test_chat_does_not_fallback_when_provider_raises_error():
    class FailingProvider:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def generate_response(self, masked_text: str) -> str:
            self.calls.append(masked_text)
            raise RuntimeError("Provider unavailable")

    provider = FailingProvider()
    secret = "My PAN is QWERT1234Z."

    with pytest.raises(RuntimeError) as exc_info:
        process_chat(secret, provider)

    assert provider.calls == ["My PAN is [PAN_1]."]
    assert "QWERT1234Z" not in str(exc_info.value)
    assert secret not in str(exc_info.value)
