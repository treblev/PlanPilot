from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class ReviewStatus(StrEnum):
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class ValidationSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class SourceMetadata(BaseModel):
    source_type: str = "screenshot"
    source_path: str
    source_app: str | None = None
    source_surface: str | None = None
    image_width: int
    image_height: int
    image_format: str
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def source_dimensions(self) -> str:
        return f"{self.image_width}x{self.image_height}"


class ValidationFinding(BaseModel):
    code: str
    severity: ValidationSeverity
    message: str
    field: str | None = None


class WorkoutCandidate(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    record_type: str = "workout"
    review_status: ReviewStatus = ReviewStatus.NEEDS_REVIEW
    source: SourceMetadata
    activity_title: str
    activity_type: str
    started_at: datetime
    distance: float
    distance_unit: str
    total_time_seconds: int
    avg_pace_seconds_per_mile: int
    avg_heart_rate_bpm: int | None = None
    max_heart_rate_bpm: int | None = None
    total_calories: int | None = None
    notes: str | None = None
    confidence: dict[str, float] = Field(default_factory=dict)
    inferred_fields: list[str] = Field(default_factory=list)
    validation_findings: list[ValidationFinding] = Field(default_factory=list)

    @field_serializer("started_at")
    def serialize_started_at(self, value: datetime) -> str:
        return value.isoformat()

    @property
    def total_time(self) -> str:
        return format_duration(self.total_time_seconds)

    @property
    def avg_pace(self) -> str:
        return format_duration(self.avg_pace_seconds_per_mile)

    def review_payload(self) -> dict[str, Any]:
        return {
            "record_type": self.record_type,
            "review_status": self.review_status,
            "source_type": self.source.source_type,
            "source_app": self.source.source_app,
            "source_surface": self.source.source_surface,
            "source_path": self.source.source_path,
            "source_dimensions": self.source.source_dimensions,
            "activity_title": self.activity_title,
            "activity_type": self.activity_type,
            "started_at": self.started_at.isoformat(),
            "distance": self.distance,
            "distance_unit": self.distance_unit,
            "total_time": self.total_time,
            "avg_pace": self.avg_pace,
            "avg_pace_unit": "per_mile",
            "avg_heart_rate_bpm": self.avg_heart_rate_bpm,
            "max_heart_rate_bpm": self.max_heart_rate_bpm,
            "total_calories": self.total_calories,
            "notes": self.notes,
        }


def format_duration(total_seconds: int) -> str:
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"
