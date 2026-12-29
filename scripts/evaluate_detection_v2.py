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
from scripts.evaluate_detection import ENTITY_TYPES, compute_metrics, score_predictions

V2_DATASET_PATH = ROOT_DIR / "tests" / "datasets" / "evaluation_v2.jsonl"
V1_REPORT_PATH = ROOT_DIR / "app" / "static" / "evaluation-results.json"
V2_REPORT_PATH = ROOT_DIR / "app" / "static" / "evaluation-v2-results.json"
V2_MD_REPORT_PATH = ROOT_DIR / "docs" / "evaluation_v2_report.md"

GROUPS = ("normal", "hinglish_messy", "difficult_formatting", "negative")


def evaluate_v2_dataset(
    dataset_path: Path = V2_DATASET_PATH,
    detector_fn=lambda text: detect_entities(text, include_nlp=False, include_email=False),
) -> dict[str, Any]:
    lines = [line for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    totals_by_type: dict[str, dict[str, int]] = {
        etype: {"support": 0, "predicted": 0, "tp": 0, "fp": 0, "fn": 0}
        for etype in ENTITY_TYPES
    }
    totals_by_group: dict[str, dict[str, int]] = {
        grp: {"total_examples": 0, "support": 0, "predicted": 0, "tp": 0, "fp": 0, "fn": 0}
        for grp in GROUPS
    }

    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_expected = 0
    total_actual = 0
    fp_examples: list[dict[str, Any]] = []
    fn_examples: list[dict[str, Any]] = []

    for line in lines:
        record = json.loads(line)
        group = record["group"]
        text = record["text"]
        expected = record.get("expected_detections", [])
        actual = detector_fn(text)

        total_expected += len(expected)
        total_actual += len(actual)

        grp_bucket = totals_by_group.setdefault(
            group, {"total_examples": 0, "support": 0, "predicted": 0, "tp": 0, "fp": 0, "fn": 0}
        )
        grp_bucket["total_examples"] += 1
        grp_bucket["support"] += len(expected)
        grp_bucket["predicted"] += len(actual)

        for item in expected:
            etype = str(item["entity_type"])
            totals_by_type.setdefault(
                etype, {"support": 0, "predicted": 0, "tp": 0, "fp": 0, "fn": 0}
            )["support"] += 1
        for item in actual:
            etype = str(item["entity_type"])
            totals_by_type.setdefault(
                etype, {"support": 0, "predicted": 0, "tp": 0, "fp": 0, "fn": 0}
            )["predicted"] += 1

        per_type_counts, tp, fp, fn = score_predictions(expected, actual)
        total_tp += tp
        total_fp += fp
        total_fn += fn

        grp_bucket["tp"] += tp
        grp_bucket["fp"] += fp
        grp_bucket["fn"] += fn

        for etype, counts in per_type_counts.items():
            target = totals_by_type[etype]
            target["tp"] += counts["tp"]
            target["fp"] += counts["fp"]
            target["fn"] += counts["fn"]

        exp_keys = Counter(
            (str(item["entity_type"]), int(item["start"]), int(item["end"]))
            for item in expected
        )
        act_keys = Counter(
            (str(item["entity_type"]), int(item["start"]), int(item["end"]))
            for item in actual
        )

        if len(fp_examples) < 10:
            for key, act_n in act_keys.items():
                if act_n > exp_keys[key] and len(fp_examples) < 10:
                    etype, s, e = key
                    fp_examples.append(
                        {
                            "id": record["id"],
                            "group": group,
                            "entity_type": etype,
                            "predicted_text": text[s:e],
                            "text": text,
                        }
                    )
        if len(fn_examples) < 10:
            for key, exp_n in exp_keys.items():
                if exp_n > act_keys[key] and len(fn_examples) < 10:
                    etype, s, e = key
                    fn_examples.append(
                        {
                            "id": record["id"],
                            "group": group,
                            "entity_type": etype,
                            "expected_text": text[s:e],
                            "text": text,
                        }
                    )

    per_type_metrics = {}
    for etype, counts in totals_by_type.items():
        metrics = compute_metrics(counts["tp"], counts["fp"], counts["fn"])
        per_type_metrics[etype] = {
            "support": counts["support"],
            "predicted": counts["predicted"],
            **metrics,
        }

    per_group_metrics = {}
    for grp, counts in totals_by_group.items():
        metrics = compute_metrics(counts["tp"], counts["fp"], counts["fn"])
        per_group_metrics[grp] = {
            "total_examples": counts["total_examples"],
            "support": counts["support"],
            "predicted": counts["predicted"],
            **metrics,
        }

    v1_baseline = {}
    if V1_REPORT_PATH.exists():
        v1_data = json.loads(V1_REPORT_PATH.read_text(encoding="utf-8"))
        v1_baseline = {
            "dataset_name": v1_data.get("dataset_name", "evaluation_v1"),
            "total_examples": v1_data.get("total_examples"),
            "total_expected_detections": v1_data.get("total_expected_detections"),
            "overall": v1_data.get("overall"),
        }

    return {
        "dataset_name": "evaluation_v2",
        "dataset_version": "2.0",
        "evaluation_date": date.today().isoformat(),
        "matching_policy": "Exact (entity_type, start, end) span match; micro-averaged.",
        "total_examples": len(lines),
        "total_expected_detections": total_expected,
        "total_actual_detections": total_actual,
        "overall": compute_metrics(total_tp, total_fp, total_fn),
        "per_type": per_type_metrics,
        "per_group": per_group_metrics,
        "false_positive_examples": fp_examples,
        "false_negative_examples": fn_examples,
        "v1_baseline": v1_baseline,
        "known_limitations": [
            "Evaluated on 1,000 synthetic messages, not real production customer conversations.",
            "Exact span matching penalises partial overlaps and unsupported UPI handles.",
            "Does not evaluate personal name or location NER (tested separately).",
            "Does not prove real-world detection accuracy or verify whether identifiers are genuine.",
        ],
    }


def write_markdown_report(report: dict[str, Any]) -> None:
    V2_MD_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    ov = report["overall"]
    v1 = report.get("v1_baseline", {})
    v1_ov = v1.get("overall", {})

    lines = [
        "# DPDP Shield - Evaluation V2 Report",
        "",
        f"- **Dataset:** `{report['dataset_name']}` (v{report['dataset_version']})",
        f"- **Evaluation date:** {report['evaluation_date']}",
        f"- **Total messages:** {report['total_examples']}",
        f"- **Labelled expected detections:** {report['total_expected_detections']}",
        f"- **Matching policy:** {report['matching_policy']}",
        "",
        "## Overall Performance",
        "",
        f"- **TP:** {ov['tp']} | **FP:** {ov['fp']} | **FN:** {ov['fn']}",
        f"- **Precision:** {ov['precision']} | **Recall:** {ov['recall']} | **F1:** {ov['f1']}",
        "",
        "## Per-Entity Performance",
        "",
        "| Entity | Support | Predicted | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for etype, s in report["per_type"].items():
        lines.append(
            f"| {etype} | {s['support']} | {s['predicted']} | {s['tp']} | {s['fp']} | {s['fn']} | {s['precision']} | {s['recall']} | {s['f1']} |"
        )

    lines.extend(
        [
            "",
            "## Per-Group Performance",
            "",
            "| Group | Messages | Support | Predicted | TP | FP | FN | Precision | Recall | F1 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for grp, s in report["per_group"].items():
        lines.append(
            f"| {grp} | {s['total_examples']} | {s['support']} | {s['predicted']} | {s['tp']} | {s['fp']} | {s['fn']} | {s['precision']} | {s['recall']} | {s['f1']} |"
        )

    lines.extend(["", "## Sample False Positives", ""])
    if report["false_positive_examples"]:
        for ex in report["false_positive_examples"]:
            lines.append(f"- `{ex['id']}` ({ex['group']}, `{ex['entity_type']}`): `{ex['predicted_text']}` in `{ex['text']}`")
    else:
        lines.append("- None observed.")

    lines.extend(["", "## Sample False Negatives", ""])
    if report["false_negative_examples"]:
        for ex in report["false_negative_examples"]:
            lines.append(f"- `{ex['id']}` ({ex['group']}, `{ex['entity_type']}`): `{ex['expected_text']}` in `{ex['text']}`")
    else:
        lines.append("- None observed.")

    lines.extend(
        [
            "",
            "## Comparison with V1",
            "",
            f"- **V1 ({v1.get('total_examples')} messages):** P={v1_ov.get('precision')}, R={v1_ov.get('recall')}, F1={v1_ov.get('f1')}",
            f"- **V2 ({report['total_examples']} messages):** P={ov['precision']}, R={ov['recall']}, F1={ov['f1']}",
            "",
            "## Limitations",
            "",
        ]
    )
    for lim in report["known_limitations"]:
        lines.append(f"- {lim}")

    V2_MD_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    report = evaluate_v2_dataset()
    V2_REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown_report(report)
    ov = report["overall"]
    print(
        f"Evaluated {report['total_examples']} V2 examples: "
        f"TP={ov['tp']} FP={ov['fp']} FN={ov['fn']} "
        f"P={ov['precision']} R={ov['recall']} F1={ov['f1']}"
    )


if __name__ == "__main__":
    main()
