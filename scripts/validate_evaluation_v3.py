import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

V1_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v1.jsonl"
V2_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v2.jsonl"
V3_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v3.jsonl"

VALID_TYPES = {"PAN", "AADHAAR", "POSSIBLE_AADHAAR", "PHONE", "UPI", "BANK_ACCOUNT"}
EXPECTED_GROUPS = {
    "normal": 60,
    "hinglish_messy": 60,
    "difficult_formatting": 60,
    "multi_pii_confusing_context": 60,
    "negative": 60,
}


def validate_v3_dataset(path: Path = V3_PATH) -> dict[str, int]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 300, f"Expected 300 rows, got {len(rows)}"

    existing_texts = set()
    for p in (V1_PATH, V2_PATH):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    existing_texts.add(json.loads(line)["text"])

    group_counts: dict[str, int] = {}
    seen_texts: set[str] = set()
    total_entities = 0

    for row in rows:
        text = row["text"]
        group = row["group"]
        group_counts[group] = group_counts.get(group, 0) + 1

        assert text not in existing_texts, f"Leakage with V1/V2 in {row['id']}"
        assert text not in seen_texts, f"Duplicate V3 message in {row['id']}"
        seen_texts.add(text)

        seen_spans: set[tuple[str, int, int]] = set()
        for item in row["expected_detections"]:
            etype = item["entity_type"]
            start = item["start"]
            end = item["end"]
            assert etype in VALID_TYPES, f"Invalid type {etype} in {row['id']}"
            assert 0 <= start < end <= len(text), f"Invalid bounds in {row['id']}"
            assert text[start:end] == item["text"], f"Span text mismatch in {row['id']}"
            key = (etype, start, end)
            assert key not in seen_spans, f"Duplicate span {key} in {row['id']}"
            seen_spans.add(key)
            total_entities += 1

        if group == "negative":
            assert row["expected_detections"] == [], f"Negative example has labels: {row['id']}"

    assert group_counts == EXPECTED_GROUPS, f"Unexpected group counts: {group_counts}"
    return {"total_messages": len(rows), "total_entities": total_entities}


if __name__ == "__main__":
    summary = validate_v3_dataset()
    print(f"Validated V3 dataset: {summary}")
