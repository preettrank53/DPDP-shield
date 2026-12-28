from collections import Counter
from datetime import date
import json
from pathlib import Path
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.scan_service import detect_entities

ENTITY_TYPES = ("PAN", "AADHAAR", "POSSIBLE_AADHAAR", "PHONE", "UPI", "BANK_ACCOUNT")
DEFAULT_DATASET_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v1.jsonl"
DEFAULT_REPORT_PATH = ROOT_DIR / "app" / "static" / "evaluation-results.json"


def compute_metrics(tp: int, fp: int, fn: int) -> dict[str, float | int]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def score_predictions(
    expected: list[dict[str, Any]],
    actual: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, int]], int, int, int]:
    expected_counts = Counter(
        (str(item["entity_type"]), int(item["start"]), int(item["end"]))
        for item in expected
    )
    actual_counts = Counter(
        (str(item["entity_type"]), int(item["start"]), int(item["end"]))
        for item in actual
    )

    per_type_counts: dict[str, dict[str, int]] = {}
    all_keys = set(expected_counts.keys()) | set(actual_counts.keys())

    total_tp = 0
    total_fp = 0
    total_fn = 0

    for key in all_keys:
        etype = key[0]
        exp_n = expected_counts[key]
        act_n = actual_counts[key]
        tp = min(exp_n, act_n)
        fp = max(0, act_n - exp_n)
        fn = max(0, exp_n - act_n)

        bucket = per_type_counts.setdefault(etype, {"tp": 0, "fp": 0, "fn": 0})
        bucket["tp"] += tp
        bucket["fp"] += fp
        bucket["fn"] += fn

        total_tp += tp
        total_fp += fp
        total_fn += fn

    return per_type_counts, total_tp, total_fp, total_fn


def evaluate_dataset(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    detector_fn=lambda text: detect_entities(text, include_nlp=False, include_email=False),
) -> dict[str, Any]:
    lines = [line for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    totals_by_type = {etype: {"tp": 0, "fp": 0, "fn": 0} for etype in ENTITY_TYPES}

    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_expected = 0
    total_actual = 0
    negative_examples = 0
    multi_pii_examples = 0

    for line in lines:
        record = json.loads(line)
        expected = record.get("expected_detections", [])
        actual = detector_fn(record["text"])

        total_expected += len(expected)
        total_actual += len(actual)
        if not expected:
            negative_examples += 1
        elif len(expected) > 1:
            multi_pii_examples += 1

        per_type_counts, tp, fp, fn = score_predictions(expected, actual)
        total_tp += tp
        total_fp += fp
        total_fn += fn

        for etype, counts in per_type_counts.items():
            target = totals_by_type.setdefault(etype, {"tp": 0, "fp": 0, "fn": 0})
            target["tp"] += counts["tp"]
            target["fp"] += counts["fp"]
            target["fn"] += counts["fn"]

    per_type_metrics = {
        etype: compute_metrics(counts["tp"], counts["fp"], counts["fn"])
        for etype, counts in totals_by_type.items()
    }

    return {
        "dataset_name": "evaluation_v1",
        "dataset_version": "1.0",
        "evaluation_date": date.today().isoformat(),
        "total_examples": len(lines),
        "total_expected_detections": total_expected,
        "total_actual_detections": total_actual,
        "negative_examples": negative_examples,
        "multi_pii_examples": multi_pii_examples,
        "overall": compute_metrics(total_tp, total_fp, total_fn),
        "per_type": per_type_metrics,
        "known_limitations": [
            "Evaluated on a 150-message synthetic dataset, not real customer conversations.",
            "Pattern and context rules can miss uncommon formats, typos, or unsupported UPI handles.",
            "Bank account and Aadhaar context rules rely on nearby labels and limited line distance.",
            "Does not detect personal names, addresses, or verify whether any identifier is genuine.",
        ],
    }


def main() -> None:
    report = evaluate_dataset()
    DEFAULT_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"Evaluated {report['total_examples']} examples: "
        f"TP={report['overall']['tp']} FP={report['overall']['fp']} FN={report['overall']['fn']} "
        f"P={report['overall']['precision']} R={report['overall']['recall']} F1={report['overall']['f1']}"
    )


if __name__ == "__main__":
    main()
