from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


# --- Base: shared fields (never used as table or API response) ---
class GymSessionBase(SQLModel):
    activity_type: str
    duration_minutes: int
    intensity: Optional[str] = None
    notes: Optional[str] = None
    logged_at: datetime = Field(default_factory=datetime.utcnow)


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
    duration_minutes: Optional[int] = None
    intensity: Optional[str] = None
    notes: Optional[str] = None
