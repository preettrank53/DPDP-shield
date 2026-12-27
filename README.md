# DPDP Shield

DPDP Shield is a safety tool that checks messages for personal information before they are shared with an AI.

## What It Does Right Now

- Checks that the message you send is not empty or too long.
- Looks for PAN-shaped numbers in your message (for example, `QWERT1234Z`).
- Tells you how many PAN-shaped numbers were found.
- Never sends your original message or PAN number back in the reply.

*Note: This only checks if text looks like a PAN number. It does not check if a PAN is real. Hiding personal details, checking other IDs (like Aadhaar or phone numbers), and connecting to an AI are coming next.*

## Project Folders

- `app/` — The main code that receives messages and checks them.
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
