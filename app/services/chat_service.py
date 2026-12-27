from typing import Any

from app.services.scan_service import prepare_ai_input, process_scan


def process_chat(text: str, provider: Any) -> dict[str, Any]:
    scan_result = process_scan(text)
    safe_text = prepare_ai_input(scan_result)
    ai_response = provider.generate_response(safe_text)

    # Never include the original input text in the returned result
    return {
        "request_id": scan_result.request_id,
        "detected_types": scan_result.detected_types,
        "detection_count": scan_result.detection_count,
        "masked_text": safe_text,
        "ai_response": ai_response,
    }
