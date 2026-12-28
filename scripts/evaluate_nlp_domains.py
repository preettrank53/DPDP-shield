from datetime import date
import json
from pathlib import Path
import sys
import time
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.detectors.nlp_context_rules import find_context_nlp_entities
from app.detectors.nlp_detector import find_nlp_entities
from scripts.evaluate_detection import compute_metrics, score_predictions

NLP_DATASET_PATH = ROOT_DIR / "tests" / "datasets" / "nlp_domain_eval_v1.jsonl"
NLP_REPORT_PATH = ROOT_DIR / "app" / "static" / "nlp-evaluation-results.json"


def _combined_nlp(text: str) -> list[dict[str, int | str]]:
    ctx = find_context_nlp_entities(text)
    spacy_only = [
        m
        for m in find_nlp_entities(text)
        if not any(
            int(m["start"]) < int(c["end"]) and int(c["start"]) < int(m["end"])
            for c in ctx
        )
    ]
    return sorted(ctx + spacy_only, key=lambda item: (int(item["start"]), int(item["end"])))


def evaluate_nlp(dataset_path: Path = NLP_DATASET_PATH) -> dict[str, Any]:
    lines = [line for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    totals = {
        "PERSON": {"tp": 0, "fp": 0, "fn": 0},
        "LOCATION": {"tp": 0, "fp": 0, "fn": 0},
    }
    total_tp = 0
    total_fp = 0
    total_fn = 0

    start_time = time.perf_counter()
    for line in lines:
        item = json.loads(line)
        expected = item["expected_nlp"]
        actual = _combined_nlp(item["text"])
        per_type, tp, fp, fn = score_predictions(expected, actual)
        total_tp += tp
        total_fp += fp
        total_fn += fn
        for etype, counts in per_type.items():
            bucket = totals.setdefault(etype, {"tp": 0, "fp": 0, "fn": 0})
            bucket["tp"] += counts["tp"]
            bucket["fp"] += counts["fp"]
            bucket["fn"] += counts["fn"]
    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

    return {
        "dataset_name": "nlp_domain_eval_v1",
        "model": "spacy/en_core_web_sm via presidio-analyzer",
        "evaluation_date": date.today().isoformat(),
        "total_examples": len(lines),
        "processing_time_ms": elapsed_ms,
        "overall": compute_metrics(total_tp, total_fp, total_fn),
        "per_type": {k: compute_metrics(v["tp"], v["fp"], v["fn"]) for k, v in totals.items()},
        "limitations": [
            "en_core_web_sm is an English NLP model; recall drops on Roman Hinglish and Devanagari Hindi.",
            "8B transformer models (such as COMI-LINGUA-NER) were not used locally due to 7.84 GB RAM limits.",
        ],
    }


if __name__ == "__main__":
    report = evaluate_nlp()
    NLP_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
