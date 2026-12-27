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
- **Simple HTML Scanner & Legal Evidence Pages:**
  - `/` — Plain HTML/CSS/JS scanner to test messages, view the detection explanation table, and copy masked output.
  - `/evidence` — Explains the DPDP Act, 2023 (Section 8), DPDP Rules, 2025 (Rule 6), and the phased commencement timeline (scheduled for 13 May 2027, checked 27 December 2026) with official PDF page exports and links.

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

## Automated Tests

Run all tests with:
```powershell
python -m pytest -v
```
The test suite covers all five detectors, multi-line context rules, masking, safety validation, web pages, and a 500-message synthetic English/Hinglish benchmark.
