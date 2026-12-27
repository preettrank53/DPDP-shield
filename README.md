# DPDP Shield

DPDP Shield is a safety tool that checks messages for personal information before they are shared with an AI.

## What It Does Right Now

- Checks that the message you send is not empty or too long.
- Looks for five types of personal details using patterns and nearby words:
  - **PAN** (for example, `QWERT1234Z`)
  - **Aadhaar** (for example, `123456789012`, `1234 5678 9012`, or `1234-5678-9012`)
  - **Indian mobile numbers** (for example, `9876543210`, `+91 98765 43210`, or `09876543210`)
  - **UPI IDs** (for example, `preet@okaxis` or `9876543210@ybl`, using a small starter list of common UPI handles)
  - **Bank account number candidates** (9–18 digit numbers placed near words like `bank account`, `account no`, `a/c`, or `khata`)
- Tells you which types were found and how many were found.
- Never sends your original message or matched values back in the reply.

*Note: Detection uses patterns and nearby context words—it does not verify whether any ID, phone number, UPI ID, or bank account is real. The UPI detector uses a limited starter list of handles, and bank account detection depends on nearby words so it can miss numbers without context. Hiding personal details and connecting to an AI are coming next.*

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
