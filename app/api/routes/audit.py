from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.audit import AuditDeleteResponse, AuditHistoryResponse
from app.security.auth import verify_api_key
from app.security.rate_limiter import enforce_gateway_rate_limit
from app.services.audit_service import AuditLogError, delete_audit_event, list_audit_events

router = APIRouter(
    prefix="/v1",
    tags=["audit"],
    dependencies=[
        Depends(verify_api_key),
        Depends(enforce_gateway_rate_limit),
    ],
)


@router.get("/audit", response_model=AuditHistoryResponse)
def get_audit_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> AuditHistoryResponse:
    try:
        items = list_audit_events(limit=limit, offset=offset)
        return AuditHistoryResponse(
            items=items,
            count=len(items),
            limit=limit,
            offset=offset,
        )
    except AuditLogError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read audit history safely.",
        ) from exc


@router.delete("/audit/{request_id}", response_model=AuditDeleteResponse)
def delete_audit_record(request_id: str) -> AuditDeleteResponse:
    try:
        deleted = delete_audit_event(request_id)
    except AuditLogError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to delete audit record safely.",
        ) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail="Audit record not found.")

    return AuditDeleteResponse(
        status="deleted",
        request_id=request_id,
        message="Local audit metadata record deleted.",
    )
