import json
from pathlib import Path

from app.services.scan_service import detect_entities

DATASET_PATH = Path(__file__).parent / "datasets" / "english_hinglish_500.jsonl"


def test_500_english_and_hinglish_messages():
    lines = DATASET_PATH.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 500

    for line in lines:
        item = json.loads(line)
        detections = detect_entities(item["text"], include_nlp=False, include_email=False)
        ordered_types = ("PAN", "AADHAAR", "POSSIBLE_AADHAAR", "PHONE", "UPI", "BANK_ACCOUNT")
        present = {str(d["entity_type"]) for d in detections}
        actual_types = [t for t in ordered_types if t in present]

        assert actual_types == item["expected_types"], (
            f"ID {item['id']} types mismatch: {actual_types} != {item['expected_types']}"
        )
        assert len(detections) == item["expected_count"], (
            f"ID {item['id']} count mismatch: {len(detections)} != {item['expected_count']}"
        )
