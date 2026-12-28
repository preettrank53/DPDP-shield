from pydantic import BaseModel


class AuditEventItem(BaseModel):
    id: int
    request_id: str
    domain: str
    provider: str
    detection_count: int
    response_detection_count: int = 0
    request_status: str
    error_category: str | None = None
    created_at: str


class AuditHistoryResponse(BaseModel):
    items: list[AuditEventItem]
    count: int
    limit: int
    offset: int


class AuditDeleteResponse(BaseModel):
    status: str
    request_id: str
    message: str
