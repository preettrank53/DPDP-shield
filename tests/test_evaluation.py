import json
from pathlib import Path

from scripts.evaluate_detection import (
    DEFAULT_DATASET_PATH,
    DEFAULT_REPORT_PATH,
    compute_metrics,
    evaluate_dataset,
    score_predictions,
)


def test_precision_recall_f1_calculations():
    metrics = compute_metrics(tp=8, fp=2, fn=2)
    assert metrics["precision"] == 0.8
    assert metrics["recall"] == 0.8
    assert metrics["f1"] == 0.8


def test_division_by_zero_handled_safely():
    metrics = compute_metrics(tp=0, fp=0, fn=0)
    assert metrics["precision"] == 0.0
    assert metrics["recall"] == 0.0
    assert metrics["f1"] == 0.0


def test_exact_span_and_wrong_entity_type_matching():
    expected = [{"entity_type": "PAN", "start": 10, "end": 20}]
    wrong_span = [{"entity_type": "PAN", "start": 10, "end": 19}]
    wrong_type = [{"entity_type": "UPI", "start": 10, "end": 20}]

    _, tp1, fp1, fn1 = score_predictions(expected, wrong_span)
    assert (tp1, fp1, fn1) == (0, 1, 1)

    _, tp2, fp2, fn2 = score_predictions(expected, wrong_type)
    assert (tp2, fp2, fn2) == (0, 1, 1)


def test_duplicate_detection_handling():
    expected = [{"entity_type": "PAN", "start": 0, "end": 10}]
    duplicated = [
        {"entity_type": "PAN", "start": 0, "end": 10},
        {"entity_type": "PAN", "start": 0, "end": 10},
    ]
    _, tp, fp, fn = score_predictions(expected, duplicated)
    assert (tp, fp, fn) == (1, 1, 0)


def test_negative_and_empty_expected_detections():
    _, tp, fp, fn = score_predictions([], [])
    assert (tp, fp, fn) == (0, 0, 0)

    _, tp_fp, fp_fp, fn_fp = score_predictions(
        [], [{"entity_type": "PHONE", "start": 0, "end": 10}]
    )
    assert (tp_fp, fp_fp, fn_fp) == (0, 1, 0)


def test_evaluation_dataset_has_unique_ids_and_valid_positions():
    lines = [
        line
        for line in DEFAULT_DATASET_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) >= 140

    seen_ids: set[str] = set()
    for line in lines:
        item = json.loads(line)
        assert item["id"] not in seen_ids
        seen_ids.add(item["id"])
        text = item["text"]
        for det in item["expected_detections"]:
            assert 0 <= det["start"] < det["end"] <= len(text)


def test_evaluation_report_contains_no_original_text():
    report = evaluate_dataset()
    serialized = json.dumps(report)
    lines = [
        json.loads(line)
        for line in DEFAULT_DATASET_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for item in lines:
        if len(item["text"]) > 15:
            assert item["text"] not in serialized
        for det in item["expected_detections"]:
            raw_val = item["text"][det["start"] : det["end"]]
            assert raw_val not in serialized

    assert DEFAULT_REPORT_PATH.exists()
