from scripts.evaluate_detection_v3 import evaluate_v3_dataset
from scripts.validate_evaluation_v3 import validate_v3_dataset


def test_v3_dataset_valid_and_no_leakage():
    summary = validate_v3_dataset()
    assert summary["total_messages"] == 300
    assert summary["total_entities"] > 0


def test_v3_evaluation_is_reproducible():
    run1 = evaluate_v3_dataset()
    run2 = evaluate_v3_dataset()
    assert run1["overall"] == run2["overall"]
    assert run1["per_type"] == run2["per_type"]
    assert run1["per_group"] == run2["per_group"]
    assert run1["dataset_sha256"] == run2["dataset_sha256"]
