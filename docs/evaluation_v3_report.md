# DPDP Shield - Evaluation V3 Challenge Benchmark Report

- **Dataset:** `evaluation_v3` (v3.0)
- **Dataset SHA-256:** `5de4a06513e3314d5335f701d3ab7951efe4f4d2a8e3625a61737ef0cf263738`
- **Frozen detector commit:** `b2e54be`
- **Evaluation date:** 2026-12-29
- **Total messages:** 300
- **Labelled expected detections:** 416
- **Annotation method:** Hand-crafted synthetic scenario builders with programmatic exact-span assembly; not independently human-reviewed.
- **Matching policy:** Exact (entity_type, start, end) span match; micro-averaged.

## Overall Performance

- **TP:** 410 | **FP:** 6 | **FN:** 6
- **Precision:** 0.9856 | **Recall:** 0.9856 | **F1:** 0.9856

## Per-Entity Performance

| Entity | Support | Predicted | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PAN | 88 | 88 | 88 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| AADHAAR | 68 | 68 | 68 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| POSSIBLE_AADHAAR | 16 | 22 | 16 | 6 | 0 | 0.7273 | 1.0 | 0.8421 |
| PHONE | 100 | 100 | 100 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| UPI | 84 | 78 | 78 | 0 | 6 | 1.0 | 0.9286 | 0.963 |
| BANK_ACCOUNT | 60 | 60 | 60 | 0 | 0 | 1.0 | 1.0 | 1.0 |

## Per-Group Performance

| Group | Messages | Support | Predicted | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| normal | 60 | 90 | 90 | 90 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| hinglish_messy | 60 | 90 | 90 | 90 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| difficult_formatting | 60 | 66 | 60 | 60 | 0 | 6 | 1.0 | 0.9091 | 0.9524 |
| multi_pii_confusing_context | 60 | 170 | 170 | 170 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| negative | 60 | 0 | 6 | 0 | 6 | 0 | 0.0 | 0.0 | 0.0 |

## Sample False Positives

- `v3_neg_004` (negative, `POSSIBLE_AADHAAR`): `917621325469` in `Invoice Number: 917621325469 for INR 42,500 has been generated.`
- `v3_neg_014` (negative, `POSSIBLE_AADHAAR`): `918797250301` in `Invoice Number: 918797250301 for INR 42,500 has been generated.`
- `v3_neg_024` (negative, `POSSIBLE_AADHAAR`): `918538507847` in `Invoice Number: 918538507847 for INR 42,500 has been generated.`
- `v3_neg_034` (negative, `POSSIBLE_AADHAAR`): `918138919542` in `Invoice Number: 918138919542 for INR 42,500 has been generated.`
- `v3_neg_044` (negative, `POSSIBLE_AADHAAR`): `917546398112` in `Invoice Number: 917546398112 for INR 42,500 has been generated.`
- `v3_neg_054` (negative, `POSSIBLE_AADHAAR`): `917967296139` in `Invoice Number: 917967296139 for INR 42,500 has been generated.`

## Sample False Negatives

- `v3_diff_005` (difficult_formatting, `UPI`): `harish.v42@jio` in `You can pay directly at harish.v42@jio anytime.`
- `v3_diff_015` (difficult_formatting, `UPI`): `manish.k31@federal` in `You can pay directly at manish.k31@federal anytime.`
- `v3_diff_025` (difficult_formatting, `UPI`): `vikram9432@indus` in `You can pay directly at vikram9432@indus anytime.`
- `v3_diff_035` (difficult_formatting, `UPI`): `diya_patel53@jio` in `You can pay directly at diya_patel53@jio anytime.`
- `v3_diff_045` (difficult_formatting, `UPI`): `anjali.s97@jio` in `You can pay directly at anjali.s97@jio anytime.`
- `v3_diff_055` (difficult_formatting, `UPI`): `tarun.b82@indus` in `You can pay directly at tarun.b82@indus anytime.`

## Comparison: V1 vs V2 vs V3

- **V1 (150 messages, historical baseline):** P=0.994, R=1.0, F1=0.997
- **V2 (1,000 messages, development/regression benchmark after targeted fixes):** P=1.0, R=1.0, F1=1.0
- **V3 (300 messages, unseen challenge benchmark on frozen detector):** P=0.9856, R=0.9856, F1=0.9856

## Limitations

- Synthetic dataset assembled programmatically from scenario builders; not independently human-annotated.
- Unlabelled UPI handles outside the 9-handle starter list remain undetected without nearby UPI context.
- Does not evaluate PERSON or LOCATION NER (tested separately).
- Does not establish real-world production accuracy.
