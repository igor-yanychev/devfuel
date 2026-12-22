from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


# --- Base: shared fields (never used as table or API response) ---
class CoffeeLogBase(SQLModel):
    drink_type: str
    size_ml: int
    caffeine_mg: Optional[int] = None
    notes: Optional[str] = None
    logged_at: datetime = Field(default_factory=datetime.utcnow)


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
    size_ml: Optional[int] = None
    caffeine_mg: Optional[int] = None
    notes: Optional[str] = None
