# DPDP Shield

**DPDP Shield** is an Indian personal data detection and masking tool built with Python and FastAPI. It scans customer support messages in English, Hinglish, and Hindi, explains why each sensitive value was detected, masks those values with numbered placeholders, and verifies the output with a fail-closed safety check before the text is shared with another service.

**Note:** DPDP Shield is a detection and masking tool—it does **not** generate customer-facing AI replies or act as a chatbot.

## What Problem It Solves

Customer support messages often contain sensitive Indian identifiers (PAN, Aadhaar, mobile numbers, UPI IDs, and bank account numbers). Forwarding raw messages to external services exposes personal data unnecessarily. DPDP Shield helps minimise that exposure by detecting and masking supported values first.

## Features

- **Five Indian PII Detectors:**
  - **PAN** (`[PAN_1]`)
  - **Aadhaar** (`[AADHAAR_1]` when supported by Aadhaar labels; `[POSSIBLE_AADHAAR_1]` when an unlabelled 12-digit number needs review; clearly labelled `Reference Number`, `Order ID`, or `Transaction ID` values are ignored)
  - **Indian Mobile Numbers** (`[PHONE_1]`, supporting `+91`, `91`, `0`, spaces, and hyphens)
  - **UPI IDs** (`[UPI_1]`, using a starter list of common UPI handles while ignoring ordinary email addresses)
  - **Bank Account Candidates** (`[BANK_ACCOUNT_1]`, using same-line and multi-line context like `Account Details:` while ignoring weak clues like a bank name alone)
- **Context-Aware Detection & Explanations:** Classifies each match as `context_supported`, `format_match`, or `needs_review` with a plain-English reason and no made-up accuracy percentages.
- **Right-to-Left Masking:** Replaces detected spans with numbered placeholders without corrupting surrounding text, punctuation, or Hindi/Unicode characters.
- **Privacy Safety Gate:** Verifies after masking that no detected original value remains and all expected placeholders are present; rejects unsafe output with a generic error.
- **Simple HTML Scanner, Legal Evidence & Evaluation Pages:**
  - `/` — Plain HTML/CSS/JS scanner to test messages, view the detection explanation table, and copy masked output.
  - `/evidence` — Explains the DPDP Act, 2023 (Section 8), DPDP Rules, 2025 (Rule 6), and the phased commencement timeline (scheduled for 13 May 2027, checked 27 December 2026) with official PDF page exports and links.
  - `/evaluation` — Displays measured precision, recall, F1, error counts, and limitations from the synthetic evaluation dataset.

## Legal Inspiration and Limitations

DPDP Shield is an educational engineering project inspired by India's Digital Personal Data Protection framework (Section 8 and Rule 6). It is **not** a legal compliance certification or legal advice. Pattern- and context-based detection cannot guarantee 100% recall on every real-world message, and does not verify whether any identifier is genuine.

## How to Run Locally

1. Open the project folder:
   ```powershell
   cd dpdp-shield
   ```

2. Activate the local virtual environment:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Start the server:
   ```powershell
   uvicorn app.main:app --reload
   ```

5. Open in your browser:
   - Scanner UI: `http://127.0.0.1:8000/`
   - Legal Evidence Page: `http://127.0.0.1:8000/evidence`
   - API Docs (Swagger UI): `http://127.0.0.1:8000/docs`
   - Health Check: `http://127.0.0.1:8000/health`

## Hybrid and Multi-Domain Detection

DPDP Shield combines **rule-based Indian PII detectors** (regex + context rules) with **local NLP entity recognition** via **Microsoft Presidio** (`presidio-analyzer`) and **spaCy** (`en_core_web_sm`). All detection runs 100% locally—customer messages are never sent to an external AI or NLP API.

- **Why combine regex and NLP?** Regex and context rules reliably catch structured identifiers (`PAN`, `AADHAAR`, `PHONE`, `UPI`, `BANK_ACCOUNT`, `EMAIL`, and labelled IDs) as well as common English/Hinglish name and location cues (`my name is ...`, `mera naam ... hai`, `live in ...`, `... mein rehta`, `mera address ...`, `Patient <Name>`), while the local spaCy NER model (`en_core_web_sm`) identifies unlabelled `PERSON` and `LOCATION` entities in English sentences.
- **Local NLP model & resources:** Uses `spacy/en_core_web_sm` (~12.8 MB, MIT licence) inside Presidio's `SpacyRecognizer` because the local machine has 7.84 GB RAM (making 8B models like `COMI-LINGUA-NER` impractical as a local default). Devanagari spans are skipped in `en_core_web_sm` to avoid false positives on Hindi verbs.
- **Three Domain Profiles (`app/config/domain_profiles.py`):**
  - `fintech` (default) — Common (`PERSON`, `LOCATION`, `EMAIL`) + Indian PII + `IFSC`
  - `healthcare` — Common + Indian PII + `PATIENT_ID`, `MEDICAL_RECORD_NUMBER`, `HEALTH_INSURANCE_ID`
  - `general_support` — Common + Indian PII + `CUSTOMER_ID`, `ORDER_ID`
- **Measured NLP Benchmark (`tests/datasets/nlp_domain_eval_v1.jsonl`, 24 messages):**
  - Run `python scripts/evaluate_nlp_domains.py` → **Overall:** `TP=27`, `FP=2`, `FN=10`, `Precision=0.931`, `Recall=0.7297`, `F1=0.8182` (`476.96 ms`).
  - **Honest limitations:** `en_core_web_sm` is an English model, so unlabelled Hinglish names/cities, Devanagari Hindi names/cities, clinical conditions, medications, and full street addresses remain unsupported or limited.

## Evaluation and Detection Performance

- **Dataset (`tests/datasets/evaluation_v1.jsonl`):** 150 independently labelled synthetic messages (167 expected detections, 30 negative examples, 34 multi-PII examples) covering individual types, multi-PII messages, multi-line/Hinglish context, difficult negatives, and ambiguous 12-digit numbers.
- **How to run:**
  ```powershell
  python scripts/evaluate_detection.py
  ```
  This writes `app/static/evaluation-results.json` using the production `detect_entities()` pipeline (without storing any raw message text or sensitive values).
- **Metric definitions:**
  - **Precision:** `TP / (TP + FP)` — of all detections reported, how many matched the exact expected type and span.
  - **Recall:** `TP / (TP + FN)` — of all expected detections, how many were found with the exact type and span.
  - **F1 score:** `2 * Precision * Recall / (Precision + Recall)`.
- **Measured results on `evaluation_v1` (2026-12-28):** `TP = 167`, `FP = 0`, `FN = 0`, `Precision = 1.0`, `Recall = 1.0`, `F1 = 1.0` across `PAN`, `AADHAAR`, `POSSIBLE_AADHAAR`, `PHONE`, `UPI`, and `BANK_ACCOUNT`.
- **Limitations:** These scores apply only to this 150-message synthetic benchmark and do **not** prove 100% real-world accuracy. Uncommon formats, typos, unsupported UPI handles, personal names, and addresses are not covered.

## AI Privacy Gateway (`POST /v1/gateway`)

`POST /v1/gateway` protects both directions of an AI call:

- **Request-side PII protection:** Scans and masks **every** message in the conversation history (`system`, `user`, `assistant`) using the selected `domain` profile (`fintech`, `healthcare`, or `general_support`), runs outbound safety validation, and forwards **only** the masked conversation to **Groq** (`GROQ_API_KEY` / `GROQ_MODEL`).
- **Response-side PII protection:** Scans the response returned by Groq using the same domain detectors, masks any detected PII, runs safety validation again, and returns only the sanitized response (`ai_response`) along with `request_detection_count` and `response_detection_count`. If response masking or safety validation fails, the gateway fails closed with HTTP `500` and never returns the unsanitized provider text.
- **Known detection limitations:** Detection combines regex, context rules, and the small English spaCy model (`en_core_web_sm`). It reduces PII exposure but does **not** guarantee 100% detection—unusual formatting, Hinglish phrasing without explicit labels, or some Indian names/locations may still be missed or misclassified.

- **Authentication:** Requires an `X-API-Key` header matching the `DPDP_API_KEY` environment variable (validated with constant-time comparison). Set `DPDP_API_KEY` in your environment or `.env` (see `.env.example`).
- **Groq Configuration:** Set `GROQ_API_KEY` and `GROQ_MODEL` (defaults to `openai/gpt-oss-20b`) in your environment or `.env`. Never commit `.env` or expose API keys in frontend JavaScript.
- **Rate Limiting & Size Limits:** Defaults to 30 requests per 60 seconds (`DPDP_RATE_LIMIT_MAX` / `DPDP_RATE_LIMIT_WINDOW`) and a 64 KB (`65,536` byte) request body limit.
- **Public Demo Pages:** `/`, `/evidence`, `/evaluation`, `/health`, `/docs`, and `POST /v1/scan` remain open for local demonstration without an API key.

## SQLite Audit Logging

Every `POST /v1/gateway` request records a metadata-only row in a local SQLite database (`data/dpdp_audit.db`, configurable via `DPDP_AUDIT_DB_PATH`, stored outside `app/static/`).

- **Audit fields (`audit_events`):** `id`, `request_id`, `domain`, `provider`, `detection_count`, `response_detection_count`, `request_status` (`success` or `failed`), `error_category` (nullable), `created_at` (UTC ISO timestamp).
- **Privacy guarantee:** Original messages, masked messages, AI responses, detected PII values, API keys, and raw exception strings are **never** stored in the database.
- **Inspecting local audit records:**
  ```powershell
  python -c "from app.services.audit_service import list_audit_events; print(list_audit_events())"
  ```

### Audit History and Deletion Endpoints

Both audit endpoints require the `X-API-Key` header (validated against `DPDP_API_KEY`). Requests without a valid key receive HTTP `401`.

- **`GET /v1/audit`** — Returns recent metadata-only audit records sorted newest first. Supports `limit` (default `20`, max `100`) and `offset` (default `0`).

  Example request:
  ```bash
  curl -H "X-API-Key: <your-DPDP_API_KEY>" "http://127.0.0.1:8000/v1/audit?limit=10&offset=0"
  ```

  Example response:
  ```json
  {
    "items": [
      {
        "id": 1,
        "request_id": "req_f1d5f753e4ef",
        "domain": "fintech",
        "provider": "groq",
        "detection_count": 1,
        "request_status": "success",
        "error_category": null,
        "created_at": "2026-12-28T12:17:44.105707+00:00"
      }
    ],
    "count": 1,
    "limit": 10,
    "offset": 0
  }
  ```

- **`DELETE /v1/audit/{request_id}`** — Deletes the matching local audit metadata record using parameterized SQL. Returns HTTP `404` if no matching `request_id` exists.

  Example request:
  ```bash
  curl -X DELETE -H "X-API-Key: <your-DPDP_API_KEY>" "http://127.0.0.1:8000/v1/audit/req_f1d5f753e4ef"
  ```

  Example response:
  ```json
  {
    "status": "deleted",
    "request_id": "req_f1d5f753e4ef",
    "message": "Local audit metadata record deleted."
  }
  ```

- **Important deletion limitation:** Deleting a record via `DELETE /v1/audit/{request_id}` only removes the local metadata row from DPDP Shield's SQLite database. It does **not** delete any masked prompts, responses, or logs retained by Groq or any other external AI provider.

**Example Request (`X-API-Key: <your-DPDP_API_KEY>`):**
```json
{
  "domain": "fintech",
  "messages": [
    {
      "role": "user",
      "content": "My name is Rahul and my PAN is ABCDE1234F"
    }
  ]
}
```

**Example Response:**
```json
{
  "status": "completed",
  "domain": "fintech",
  "masked_messages": [
    {
      "role": "user",
      "content": "My name is [PERSON_1] and my PAN is [PAN_1]"
    }
  ],
  "total_detections": 2,
  "provider_status": "connected",
  "ai_response": "..."
}
```

## Security Controls & Deployment Prerequisites

- **Security controls:**
  - `POST /v1/gateway`, `GET /v1/audit`, and `DELETE /v1/audit/{request_id}` require `X-API-Key` (constant-time `secrets.compare_digest` check against `DPDP_API_KEY`; fails closed with `503` if unset).
  - Sliding-window rate limiting and a 64 KB (`65,536` byte) request body limit on the gateway; rate limiting also protects `/v1/audit` endpoints.
  - Strict Pydantic schema validation (`extra="forbid"`, plain string `content` only, bounded message count/length).
  - Fail-closed masking safety validation on both request messages and Groq responses.
  - Parameterized SQLite queries (`sqlite3` with a 5-second busy timeout) and metadata-only audit storage outside `app/static/`.
- **Deployment prerequisites:**
  - Python 3.11+ and dependencies from `requirements.txt`.
  - Set `DPDP_API_KEY`, `GROQ_API_KEY`, and `GROQ_MODEL` as server-side environment variables—never expose them in browser JavaScript.
  - Mount **persistent storage** for `DPDP_AUDIT_DB_PATH` (e.g., a persistent disk on your hosting platform); ephemeral container filesystems lose SQLite audit data on restart or redeploy.
  - If running behind a reverse proxy, configure Uvicorn `--proxy-headers` with trusted proxy IPs so rate limiting uses the real client IP rather than the proxy IP.
- **Compliance & accuracy disclaimer:** DPDP Shield reduces PII exposure through rule-based, context-aware, and lightweight NLP detection, but detection is **not** guaranteed to be complete. Passing automated tests does not make an application production-secure or constitute legal/DPDP Act compliance certification.

## Automated Tests

Run all tests with:
```powershell
python -m pytest -v
```
The test suite covers all five detectors, multi-line context rules, masking, safety validation, web pages, evaluation metrics, and a 500-message synthetic English/Hinglish benchmark.
