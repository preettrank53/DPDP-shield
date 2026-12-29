# DPDP Shield - Evaluation V2 Report

- **Dataset:** `evaluation_v2` (v2.0)
- **Evaluation date:** 2026-12-29
- **Total messages:** 1000
- **Labelled expected detections:** 1358
- **Matching policy:** Exact (entity_type, start, end) span match; micro-averaged.

## Overall Performance

- **TP:** 1317 | **FP:** 1 | **FN:** 41
- **Precision:** 0.9992 | **Recall:** 0.9698 | **F1:** 0.9843

## Per-Entity Performance

| Entity | Support | Predicted | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PAN | 367 | 367 | 367 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| AADHAAR | 191 | 191 | 191 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| POSSIBLE_AADHAAR | 42 | 42 | 42 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| PHONE | 383 | 384 | 383 | 1 | 0 | 0.9974 | 1.0 | 0.9987 |
| UPI | 233 | 192 | 192 | 0 | 41 | 1.0 | 0.824 | 0.9035 |
| BANK_ACCOUNT | 142 | 142 | 142 | 0 | 0 | 1.0 | 1.0 | 1.0 |

## Per-Group Performance

| Group | Messages | Support | Predicted | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| normal | 250 | 450 | 450 | 450 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| hinglish_messy | 250 | 450 | 450 | 450 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| difficult_formatting | 250 | 458 | 417 | 417 | 0 | 41 | 1.0 | 0.9105 | 0.9531 |
| negative | 250 | 0 | 1 | 0 | 1 | 0 | 0.0 | 0.0 | 0.0 |

## Sample False Positives

- `v2_neg_001` (negative, `PHONE`): `918853857511` in `Bank Name: HDFC Bank
Reference Number: 918853857511
Please check transaction status.`

## Sample False Negatives

- `v2_diff_004` (difficult_formatting, `UPI`): `suresh.m59@airtel` in `Please send cashback to my UPI ID suresh.m59@airtel today.`
- `v2_diff_010` (difficult_formatting, `UPI`): `rahul.k65@airtel` in `Please send cashback to my UPI ID rahul.k65@airtel today.`
- `v2_diff_016` (difficult_formatting, `UPI`): `suresh.m51@kotak` in `Please send cashback to my UPI ID suresh.m51@kotak today.`
- `v2_diff_022` (difficult_formatting, `UPI`): `rahul.k38@kotak` in `Please send cashback to my UPI ID rahul.k38@kotak today.`
- `v2_diff_028` (difficult_formatting, `UPI`): `priya9249@airtel` in `Please send cashback to my UPI ID priya9249@airtel today.`
- `v2_diff_034` (difficult_formatting, `UPI`): `anita.d57@kotak` in `Please send cashback to my UPI ID anita.d57@kotak today.`
- `v2_diff_040` (difficult_formatting, `UPI`): `kiran8850@federal` in `Please send cashback to my UPI ID kiran8850@federal today.`
- `v2_diff_046` (difficult_formatting, `UPI`): `neha_s68@federal` in `Please send cashback to my UPI ID neha_s68@federal today.`
- `v2_diff_052` (difficult_formatting, `UPI`): `rahul.k41@federal` in `Please send cashback to my UPI ID rahul.k41@federal today.`
- `v2_diff_058` (difficult_formatting, `UPI`): `anita.d56@kotak` in `Please send cashback to my UPI ID anita.d56@kotak today.`

## Comparison with V1

- **V1 (150 messages):** P=0.994, R=1.0, F1=0.997
- **V2 (1000 messages):** P=0.9992, R=0.9698, F1=0.9843

## Limitations

- Evaluated on 1,000 synthetic messages, not real production customer conversations.
- Exact span matching penalises partial overlaps and unsupported UPI handles.
- Does not evaluate personal name or location NER (tested separately).
- Does not prove real-world detection accuracy or verify whether identifiers are genuine.
