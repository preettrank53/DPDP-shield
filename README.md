# DPDP Shield

DPDP Shield is a safety tool that checks messages for personal information before they are shared with an AI.

## What It Does Right Now

- Checks that the message you send is not empty or too long.
- Looks for five types of personal details using patterns and nearby words:
  - **PAN** (for example, `QWERT1234Z`)
  - **Aadhaar** (context-supported `AADHAAR` when near labels like `Aadhaar`, `Aadhar`, `UID`, or `आधार`; bare 12-digit numbers without context are flagged as `POSSIBLE_AADHAAR` for review and still masked, while clearly labelled `Reference Number`, `Order ID`, or `Transaction ID` values are ignored)
  - **Indian mobile numbers** (for example, `9876543210`, `+91 98765 43210`, or `09876543210`)
  - **UPI IDs** (for example, `preet@okaxis` or `9876543210@ybl`, using a small starter list of common UPI handles)
  - **Bank account number candidates** (9–18 digit numbers using same-line and multi-line context—such as `Account Details:` or `Account Number:` followed by a number on the next line—while ignoring weak clues like a bank name alone or unrelated labels like `Reference Number`, `Order ID`, or `Phone`)
- Tells you which types were found and how many were found (after resolving overlapping matches, such as preferring a bank account match over a bare Aadhaar match on the same digits, or a full UPI ID over a phone number inside it).
- Hides (masks) all detected values by replacing them with placeholders like `[PAN_1]`, `[AADHAAR_1]`, `[PHONE_1]`, `[UPI_1]`, and `[BANK_ACCOUNT_1]` (numbered separately for each type when multiple values appear).
- Provides consistent detection explanations (`detections`) across all five types, classifying each match as `context_supported` (clear field label nearby or on the previous line), `format_match` (specific format without an explicit label), or `needs_review` (ambiguous 12-digit number).
- Supports multi-line customer messages (English, Hinglish, and Hindi) while stopping field context at blank lines or unrelated labels like `Reference Number`.
- Runs a **privacy safety gate** on the masked text before returning it—if a known detected value still appears, a placeholder is missing, or positions are invalid, the request is rejected with a generic error instead of returning the original text.
- Tested against messy Hinglish, multiple values, repeated values, punctuation/spacing variations, Unicode (Hindi Devanagari) text, and a 500-message synthetic English/Hinglish test set.
- Includes a chat service (`app/services/chat_service.py`) and a mock AI provider (`app/providers/mock_provider.py`) for local testing—ensuring only validated masked text is passed to the provider.
- Returns `masked_text` instead of your original message, and never sends matched personal values back in the reply.

*Note: Masking and the safety gate only check what our five pattern and context detectors find—they do not guarantee that every possible personal detail has been removed, and they do not verify whether any ID or account is real. A mock provider is used for testing right now; real AI provider integration and production deployment are not complete yet.*

## Project Folders

- `app/` — The main code that receives messages, detects personal details, and masks them.
- `tests/` — Automatic checks to make sure everything works properly.

## How to Run It on Your Computer

1. Open the project folder:
   ```powershell
   cd dpdp-shield
   ```

2. Turn on the local Python environment:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the required tools:
   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Start the app:
   ```powershell
   uvicorn app.main:app --reload
   ```

5. Open these links in your browser:
   - `http://127.0.0.1:8000/` — Welcome page
   - `http://127.0.0.1:8000/health` — Checks if the app is running
   - `http://127.0.0.1:8000/docs` — Test page where you can try sending messages
