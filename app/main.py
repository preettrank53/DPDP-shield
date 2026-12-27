from fastapi import FastAPI

from app.api.routes.scan import router as scan_router

app = FastAPI(
    title="DPDP Shield",
    description="Privacy-focused AI API gateway for detecting and masking sensitive Indian PII.",
    version="0.1.0",
)

app.include_router(scan_router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Welcome to DPDP Shield"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "project": "DPDP Shield"}
