from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ObservationStatus(StrEnum):
    OBSERVED = "observed"
    NOT_COLLECTED = "not_collected"
    MISSING = "missing"
    FETCH_FAILED = "fetch_failed"
    INVALID = "invalid"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    PRIMARY = "primary"
    REPORTED = "reported"
    SPECULATIVE = "speculative"
    UNKNOWN = "unknown"


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observation_id: str | None = None
    indicator_id: str = Field(min_length=1)
    region: str = Field(min_length=2, max_length=16)
    observation_period: str = Field(min_length=1)
    value: float | None
    unit: str = Field(min_length=1)
    published_at: date | None = None
    retrieved_at: datetime | None = None
    source_id: str = Field(min_length=1)
    source_url: str | None = None
    source_organization: str | None = None
    source_license: str | None = None
    source_last_updated: date | None = None
    status: ObservationStatus
    verification_status: VerificationStatus = VerificationStatus.UNKNOWN
    is_demo: bool = False
    revision: int = Field(default=1, ge=1)
    notes: str | None = None

    @model_validator(mode="after")
    def value_matches_status(self) -> "Observation":
        if self.status == ObservationStatus.OBSERVED and self.value is None:
            raise ValueError("observed records must include a value")
        if self.status != ObservationStatus.OBSERVED and self.value is not None:
            raise ValueError("non-observed records must not infer a value")
        if self.is_demo and self.status == ObservationStatus.OBSERVED and not self.notes:
            raise ValueError("demo observations must be clearly explained")
        return self
