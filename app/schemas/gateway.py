from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config.domain_profiles import DEFAULT_DOMAIN, get_domain_profile


class GatewayMessage(BaseModel):
    # Reject extra fields (e.g. attachments or tool_calls) instead of ignoring unscanned data
    model_config = ConfigDict(extra="forbid")

    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1, max_length=10000)

    @field_validator("content")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content must not be empty or whitespace-only")
        return value


class GatewayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str = Field(default=DEFAULT_DOMAIN)
    messages: list[GatewayMessage] = Field(..., min_length=1, max_length=50)

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        get_domain_profile(value)
        return value


class GatewayResponse(BaseModel):
    status: str
    domain: str
    masked_messages: list[GatewayMessage]
    total_detections: int
    request_detection_count: int = 0
    response_detection_count: int = 0
    provider_status: str
    ai_response: str | None = None
