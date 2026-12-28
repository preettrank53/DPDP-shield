import os
import secrets

from fastapi import Header, HTTPException


def verify_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> str:
    expected_key = os.getenv("DPDP_API_KEY", "").strip()
    if not expected_key:
        # Fail closed when server key is not configured
        raise HTTPException(status_code=503, detail="Gateway authentication is not configured.")

    if not x_api_key or not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")

    return x_api_key
