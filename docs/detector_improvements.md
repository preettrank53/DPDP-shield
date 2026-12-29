# Detector Improvements (UPI Coverage and Phone Negative Context)

This document records the targeted improvements made to address the two weaknesses exposed by the 1,000-message V2 benchmark (`docs/evaluation_v2_report.md`). V2 is now treated as a **synthetic development/regression benchmark** rather than an untouched final holdout.

## 1. UPI Handle Coverage (`app/detectors/upi_detector.py`)

- **Original weakness:** `_UPI_PATTERN` only matched a 9-handle allowlist (`okaxis`, `okhdfcbank`, `oksbi`, `okicici`, `ybl`, `ibl`, `axl`, `paytm`, `upi`), causing 41 false negatives on valid UPI IDs such as `suresh.m51@kotak`, `kiran8850@federal`, and `suresh.m59@airtel` even when preceded by `"UPI ID"`.
- **Fix added:** Added a context-supported fallback (`_CONTEXT_UPI_PATTERN`) that matches plausible `<username>@<bank_handle>` formats (letters-only handle, no dot/TLD) when `has_nearby_label()` finds an explicit UPI label (`UPI`, `UPI ID`, `UPI address`, `UPI number`, `VPA`, `payment id`, `send to UPI`).
- **Safeguards:** Ordinary email addresses (`.com`, `.in`), social media handles (`@rahul`), and unlabelled `@unknownbank` strings remain ignored.
- **New unit tests (`tests/test_upi_detector.py`):**
  - Positive: `@kotak` with `"UPI ID"`, `@federal` with `"UPI address"`, mixed-case/punctuation `@Airtel` with `"Send to UPI"`, and Hinglish `"upi id ... @kotak"`.
  - Negative: social media handle / broken `@` symbols, and email addresses even in support messages mentioning `"UPI"`.

## 2. Phone False-Positive Suppression (`app/detectors/phone_detector.py`)

- **Original weakness:** `_PHONE_PATTERN` matched `918853857511` in `"Bank Name: HDFC Bank\nReference Number: 918853857511\nPlease check transaction status."` as a `91`-prefixed 10-digit Indian mobile number.
- **Fix added:** Added `_is_suppressed_by_negative_context()` using `has_nearby_label()` for non-phone numeric labels (`Reference Number`, `Ref No`, `Transaction ID`, `Txn ID`, `UTR`, `Order ID`, `Invoice Number`). When a positive phone label (`Phone`, `Mobile`, `Contact`, `WhatsApp`) appears closer to the number than a negative label on the same line, the real phone number is preserved.
- **New unit tests (`tests/test_phone_detector.py`):**
  - Negative: exact V2 `Reference Number: 918853857511` case, plus `Reference Number`, `Transaction ID`, `UTR`, `Order ID`, and `Invoice Number` examples.
  - Positive: genuine phone number near a transaction reference in the same message (`Order ID: 918853857511, Mobile: 9876543210`), and Hinglish phone with explicit label.

## 3. Before-and-After Benchmark Results

| Benchmark | Before | After |
| --- | --- | --- |
| **V1 (150 messages)** | `TP=167, FP=1, FN=0, P=0.994, R=1.0, F1=0.997` | `TP=167, FP=1, FN=0, P=0.994, R=1.0, F1=0.997` |
| **V2 (1,000 messages, regression)** | `TP=1317, FP=1, FN=41, P=0.9992, R=0.9698, F1=0.9843` | `TP=1358, FP=0, FN=0, P=1.0, R=1.0, F1=1.0` |
| **V2 UPI** | `Support=233, TP=192, FN=41, Recall=0.824` | `Support=233, TP=233, FN=0, Recall=1.0` |
| **V2 PHONE** | `Support=383, TP=383, FP=1, Precision=0.9974` | `Support=383, TP=383, FP=0, Precision=1.0` |

## 4. Remaining Limitations

- Unlabelled UPI IDs with handles outside the 9-handle starter list (no nearby UPI label) will still be missed.
- Because the detectors were updated after inspecting V2 failures, V2's 100% score reflects regression verification rather than unseen-data generalization; a fresh holdout set is needed for final evaluation.
