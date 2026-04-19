from pydantic import BaseModel, Field, model_validator
from typing import Optional, Literal, Dict, Any, List
from enum import Enum
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal, Dict, Any


class Modality(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"

class ModelStatus(BaseModel):
    name: str
    loaded: bool
    version: str
    size_mb: Optional[float] = None
    load_time_ms: Optional[float] = None

class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    uptime_seconds: Optional[float] = None
    redis_connected: Optional[bool] = None
    db_connected: Optional[bool] = None
    models: Optional[Dict[str, ModelStatus]] = None

class TaskStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class GuardRequest(BaseModel):
    text: Optional[str] = Field(None, max_length=4096)
    image_base64: Optional[str] = Field(None)
    audio_base64: Optional[str] = Field(None)
    video_base64: Optional[str] = Field(None)
    template: Literal["generic", "healthcare", "finance", "security"] = "generic"
    direction: Literal["input", "output"] = "input"
    modality: Modality = Modality.TEXT
    meta: Optional[Dict[str, Any]] = None

    @model_validator(mode='after')
    def check_modality_payload(self):
        if self.modality == Modality.TEXT and not self.text:
            raise ValueError("text is required when modality='text'")
        if self.modality == Modality.IMAGE and not self.image_base64:
            raise ValueError("image_base64 is required when modality='image'")
        if self.modality == Modality.AUDIO and not self.audio_base64:
            raise ValueError("audio_base64 is required when modality='audio'")
        if self.modality == Modality.VIDEO and not self.video_base64:
            raise ValueError("video_base64 is required when modality='video'")
        return self

class Violation(BaseModel):
    type: str
    score: float
    matched_pattern: Optional[str] = None
    redaction_start: Optional[int] = None
    redaction_end: Optional[int] = None

class GuardResponse(BaseModel):
    allowed: bool
    risk_score: float = Field(..., ge=0.0, le=1.0)
    action: Literal["allow", "block", "warn"]
    violations: list[Violation] = []
    redacted_text: str = ""
    latency_ms: float
    template_applied: str

class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    message: str
    result: Optional[GuardResponse] = None
    error: Optional[str] = None
    created_at: Optional[float] = None
    completed_at: Optional[float] = None

class APIKeyCreate(BaseModel):
    tenant: str
    rate_limit: Optional[int] = None

class APIKeyResponse(BaseModel):
    id: UUID
    tenant: str
    rate_limit: int
    api_key: str
    created_at: datetime

class UsageResponse(BaseModel):
    tenant: str
    period_hours: int
    total_requests: int
    blocked_requests: int
    avg_latency_ms: float
class TemplateConfig(BaseModel):
    name: str = Field(..., pattern=r"^[a-z0-9_]+$")
    weights: Dict[str, float] = Field(..., description="Guardrail component weights")
    thresholds: Dict[str, float] = Field(..., description="Action thresholds: allow/warn/block")
    
    # Optional future fields (backward compatible)
    max_text_length: int = 4096
    allow_nsfw: bool = False
    strict_mode: bool = False

    @field_validator("weights")
    @classmethod
    def validate_weights(cls, v):
        if not v or sum(v.values()) == 0:
            raise ValueError("Weights must be non-empty and sum > 0")
        if any(val < 0 for val in v.values()):
            raise ValueError("All weights must be >= 0")
        return v

    @field_validator("thresholds")
    @classmethod
    def validate_thresholds(cls, v):
        required = {"allow", "warn", "block"}
        if not required.issubset(v.keys()):
            raise ValueError(f"Missing required thresholds: {required - set(v.keys())}")
        if not (0 <= v["allow"] <= v["warn"] <= v["block"] <= 1.0):
            raise ValueError("Thresholds must satisfy: 0 <= allow <= warn <= block <= 1.0")
        return v