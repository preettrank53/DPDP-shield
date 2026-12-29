import json
from pathlib import Path

from scripts.evaluate_detection_v2 import V2_DATASET_PATH, evaluate_v2_dataset

V1_DATASET_PATH = Path(__file__).resolve().parent.parent / "tests" / "datasets" / "evaluation_v1.jsonl"


def test_v2_dataset_composition_and_ground_truth_spans():
    lines = [
        json.loads(line)
        for line in V2_DATASET_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) == 1000

    group_counts: dict[str, int] = {}
    v1_texts = {
        json.loads(line)["text"]
        for line in V1_DATASET_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }

    for rec in lines:
        group_counts[rec["group"]] = group_counts.get(rec["group"], 0) + 1
        assert rec["text"] not in v1_texts
        for item in rec["expected_detections"]:
            assert rec["text"][item["start"]:item["end"]] == item["text"]

    assert group_counts == {
        "normal": 250,
        "hinglish_messy": 250,
        "difficult_formatting": 250,
        "negative": 250,
    }


def test_v2_evaluation_is_reproducible():
    run1 = evaluate_v2_dataset()
    run2 = evaluate_v2_dataset()
    assert run1["overall"] == run2["overall"]
    assert run1["per_type"] == run2["per_type"]
    assert run1["per_group"] == run2["per_group"]
