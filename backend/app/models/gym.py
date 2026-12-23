import enum
from datetime import datetime
from typing import Optional

from pydantic import field_validator
from sqlmodel import Field, SQLModel

from ..datetime_utils import to_naive_utc, utc_now


class Intensity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


# --- Base: shared fields (never used as table or API response) ---
class GymSessionBase(SQLModel):
    activity_type: str
    duration_minutes: int = Field(gt=0)
    intensity: Optional[Intensity] = None
    notes: Optional[str] = None
    logged_at: datetime = Field(default_factory=utc_now)

    @field_validator("activity_type")
    @classmethod
    def activity_type_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("activity_type must not be empty")
        return v.strip()

    @field_validator("logged_at")
    @classmethod
    def normalize_logged_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        return to_naive_utc(v) if v else v


# --- Table: DB model (has table=True, auto id) ---
class GymSession(GymSessionBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


# --- Create: input schema (no id) ---
class GymSessionCreate(GymSessionBase):
    pass


# --- Public: output schema (includes id) ---
class GymSessionPublic(GymSessionBase):
    id: int


# --- Update: partial update schema (all fields optional) ---
class GymSessionUpdate(SQLModel):
    activity_type: Optional[str] = None
    duration_minutes: Optional[int] = Field(default=None, gt=0)
    intensity: Optional[Intensity] = None
    notes: Optional[str] = None
    logged_at: Optional[datetime] = None

    @field_validator("activity_type")
    @classmethod
    def activity_type_not_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if not v.strip():
            raise ValueError("activity_type must not be empty")
        return v.strip()

    @field_validator("logged_at")
    @classmethod
    def normalize_logged_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        return to_naive_utc(v) if v else v
