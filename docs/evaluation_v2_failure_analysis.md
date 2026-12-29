# Evaluation V2 Failure Analysis

This document audits the failures observed on the frozen 1,000-message synthetic V2 benchmark (`tests/datasets/evaluation_v2.jsonl`, `evaluation-v2-results.json`: `TP=1317`, `FP=1`, `FN=41`, `Precision=0.9992`, `Recall=0.9698`, `F1=0.9843`). No detector code or V2 dataset/results were modified during this audit.

## 1. UPI False Negatives (41 missed detections, Recall = 82.4%)

All 41 false negatives occurred in the `difficult_formatting` group.

### Missed-Pattern Groups

| Handle / Provider | Missed Count | Example Pattern |
| --- | ---: | --- |
| `@kotak` | 16 | `Please send cashback to my UPI ID suresh.m51@kotak today.` |
| `@federal` | 16 | `Please send cashback to my UPI ID kiran8850@federal today.` |
| `@airtel` | 9 | `Please send cashback to my UPI ID suresh.m59@airtel today.` |

### Root Cause Classification

- **Issue type:** Detector coverage (and missing context fallback).
- **Why it happened:** `app/detectors/upi_detector.py` restricts `_UPI_PATTERN` to a 9-handle allowlist (`okaxis`, `okhdfcbank`, `oksbi`, `okicici`, `ybl`, `ibl`, `axl`, `paytm`, `upi`). Even when an explicit `"UPI ID"` label precedes the value, any valid-looking `<username>@<handle>` outside that starter list is ignored.

### Suggested Fixes (Not Yet Implemented)

1. Expand the UPI handle allowlist to include major Indian bank/PSP handles (such as `kotak`, `federal`, `airtel`, `jio`, `sbi`, `icici`, `hdfcbank`, `axisbank`, `postbank`, `barodampay`, `indus`, `pnb`).
2. Add a context-supported fallback: when an explicit UPI label (`UPI`, `UPI ID`, `VPA`, `payment id`) appears nearby, match `<local>@<bank_handle>` (without a TLD dot like `.com`/`.in`) so new PSP handles are still protected without matching ordinary email addresses.

---

## 2. Phone False Positive (1 false positive, Precision = 99.74%)

### Failing Example (`v2_neg_001`, group `negative`)

```text
Bank Name: HDFC Bank
Reference Number: 918853857511
Please check transaction status.
```

- **Predicted:** `PHONE` on `918853857511` (`start=39`, `end=51`).

### Root Cause Classification

- **Issue type:** Format ambiguity and missing negative context suppression.
- **Why it happened:** `app/detectors/phone_detector.py` uses:
  ```regex
  (?<![A-Za-z0-9+])(?:\+91[\s-]?|91[\s-]?|0[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![A-Za-z0-9])
  ```
  Because `918853857511` is 12 digits long and starts with `91` followed by `8`, the regex interprets `91` as an unseparated country code and `8853857511` as a 10-digit mobile number. Meanwhile, `scan_service.py` does not suppress `PHONE` when a negative non-phone label (`Reference Number:`) precedes an unseparated 12-digit `91...` sequence.

### Suggested Fixes (Not Yet Implemented)

1. Require either a separator (`+91 `, `91-`, `91 `) or a phone-related label (`phone`, `mobile`, `contact`, `whatsapp`) before treating an unseparated 12-digit `91...` number as `PHONE`, or suppress bare `91`-prefixed 12-digit `PHONE` candidates when preceded by an explicit non-phone label (`Reference Number`, `Transaction ID`, `Order ID`, `UTR`).
2. Re-evaluate after fixes on a fresh, separately reviewed holdout dataset (keeping V2 frozen as a regression dataset).
