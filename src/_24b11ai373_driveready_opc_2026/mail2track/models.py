from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ApplicationStatus = Literal[
    "applied",
    "shortlisted",
    "interview",
    "rejected",
    "offer",
]


class ApplicationDraft(BaseModel):
    """Application details extracted from a user message or email."""

    model_config = ConfigDict(str_strip_whitespace=True)

    company: str = Field(default="", description="Company name, or empty if missing")
    role: str = Field(default="", description="Job title, or empty if missing")
    deadline: str = Field(
        default="unknown",
        description="Deadline in YYYY-MM-DD format, or 'unknown' if not stated",
    )
    status: ApplicationStatus | None = Field(
        default=None,
        description="Application status, or null if not stated",
    )

    @field_validator("deadline")
    @classmethod
    def validate_deadline(cls, value: str) -> str:
        if value.lower() == "unknown":
            return "unknown"
        try:
            date.fromisoformat(value)
        except ValueError as error:
            raise ValueError("deadline must be YYYY-MM-DD or 'unknown'") from error
        return value

    def missing_fields(self) -> list[str]:
        missing = []
        if not self.company:
            missing.append("company")
        if not self.role:
            missing.append("role")
        if self.status is None:
            missing.append("status")
        return missing
