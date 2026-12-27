from pydantic import BaseModel, Field, field_validator


class ScanRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)

    @field_validator("text")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be empty or whitespace-only")
        return value


class ScanResponse(BaseModel):
    # Never send the user's text or PAN back
    request_id: str
    status: str
    original_length: int
    detected_types: list[str]
    detection_count: int
    masked_text: str
    message: str
