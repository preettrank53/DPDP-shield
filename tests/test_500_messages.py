import json
from pathlib import Path

from app.services.scan_service import process_scan

DATASET_PATH = Path(__file__).parent / "datasets" / "english_hinglish_500.jsonl"


def test_500_english_and_hinglish_messages():
    lines = DATASET_PATH.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 500

    for line in lines:
        item = json.loads(line)
        result = process_scan(item["text"])

        assert result.detected_types == item["expected_types"], (
            f"ID {item['id']} types mismatch: {result.detected_types} != {item['expected_types']} "
            f"for {item['text']!r}"
        )
        assert result.detection_count == item["expected_count"], (
            f"ID {item['id']} count mismatch: {result.detection_count} != {item['expected_count']} "
            f"for {item['text']!r}"
        )
        for secret in item["secrets"]:
            assert secret not in result.masked_text, (
                f"ID {item['id']} leaked secret in masked_text"
            )
