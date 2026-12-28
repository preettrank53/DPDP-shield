from pydantic import BaseModel, Field, field_validator

from app.config.domain_profiles import DEFAULT_DOMAIN, get_domain_profile


class ScanRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    domain: str = Field(default=DEFAULT_DOMAIN)

    @field_validator("text")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be empty or whitespace-only")
        return value

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        get_domain_profile(value)
        return value


class DetectionExplanation(BaseModel):
    entity_type: str
    confidence: str
    reason: str
    placeholder: str


class ScanResponse(BaseModel):
    # Never send the user's text or detected values back
    request_id: str
    status: str
    domain: str = DEFAULT_DOMAIN
    original_length: int
    detected_types: list[str]
    detection_count: int
    masked_text: str
    detections: list[DetectionExplanation] = []
    message: str
