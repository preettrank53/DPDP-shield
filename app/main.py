from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

from app.api.routes.audit import router as audit_router
from app.api.routes.gateway import router as gateway_router
from app.api.routes.scan import router as scan_router

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="DPDP Shield",
    description="Indian personal data detection and masking tool.",
    version="0.1.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(scan_router)
app.include_router(gateway_router)
app.include_router(audit_router)


@app.get("/", include_in_schema=False)
def scanner_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/evidence", include_in_schema=False)
def evidence_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "evidence.html")


@app.get("/evaluation", include_in_schema=False)
def evaluation_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "evaluation.html")


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "project": "DPDP Shield"}
