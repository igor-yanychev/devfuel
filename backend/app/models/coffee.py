from datetime import datetime
from typing import Optional

from pydantic import field_validator
from sqlmodel import Field, SQLModel

from ..datetime_utils import to_naive_utc, utc_now


# --- Base: shared fields (never used as table or API response) ---
class CoffeeLogBase(SQLModel):
    drink_type: str
    size_ml: int = Field(gt=0)
    caffeine_mg: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None
    logged_at: datetime = Field(default_factory=utc_now)

    @field_validator("drink_type")
    @classmethod
    def drink_type_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("drink_type must not be empty")
        return v.strip()

    @field_validator("logged_at")
    @classmethod
    def normalize_logged_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        return to_naive_utc(v) if v else v


# --- Table: DB model (has table=True, auto id) ---
class CoffeeLog(CoffeeLogBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


# --- Create: input schema (no id) ---
class CoffeeLogCreate(CoffeeLogBase):
    pass


# --- Public: output schema (includes id) ---
class CoffeeLogPublic(CoffeeLogBase):
    id: int


# --- Update: partial update schema (all fields optional) ---
class CoffeeLogUpdate(SQLModel):
    drink_type: Optional[str] = None
    size_ml: Optional[int] = Field(default=None, gt=0)
    caffeine_mg: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None
    logged_at: Optional[datetime] = None

    @field_validator("drink_type")
    @classmethod
    def drink_type_not_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if not v.strip():
            raise ValueError("drink_type must not be empty")
        return v.strip()

    @field_validator("logged_at")
    @classmethod
    def normalize_logged_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        return to_naive_utc(v) if v else v
