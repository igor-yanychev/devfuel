from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from ..database import get_session
from ..models.coffee import (
    CoffeeLog,
    CoffeeLogCreate,
    CoffeeLogPublic,
    CoffeeLogUpdate,
)

router = APIRouter(prefix="/api/coffee", tags=["coffee"])


@router.post("/", response_model=CoffeeLogPublic, status_code=201)
def create_coffee(
    coffee: CoffeeLogCreate, session: Session = Depends(get_session)
) -> CoffeeLog:
    """Create a new coffee log entry."""
    db_coffee = CoffeeLog.model_validate(coffee)
    session.add(db_coffee)
    session.commit()
    session.refresh(db_coffee)
    return db_coffee


@router.get("/", response_model=list[CoffeeLogPublic])
def list_coffees(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[CoffeeLog]:
    """List coffee log entries with pagination."""
    statement = (
        select(CoffeeLog)
        .order_by(CoffeeLog.logged_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return session.exec(statement).all()


@router.get("/{coffee_id}", response_model=CoffeeLogPublic)
def get_coffee(coffee_id: int, session: Session = Depends(get_session)) -> CoffeeLog:
    """Get a single coffee log entry by ID."""
    coffee = session.get(CoffeeLog, coffee_id)
    if not coffee:
        raise HTTPException(status_code=404, detail="Coffee log not found")
    return coffee


@router.patch("/{coffee_id}", response_model=CoffeeLogPublic)
def update_coffee(
    coffee_id: int,
    coffee_update: CoffeeLogUpdate,
    session: Session = Depends(get_session),
) -> CoffeeLog:
    """Update a coffee log entry (partial update)."""
    coffee = session.get(CoffeeLog, coffee_id)
    if not coffee:
        raise HTTPException(status_code=404, detail="Coffee log not found")
    update_data = coffee_update.model_dump(exclude_unset=True)
    for field in ("drink_type", "size_ml", "logged_at"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")
    coffee.sqlmodel_update(update_data)
    session.add(coffee)
    session.commit()
    session.refresh(coffee)
    return coffee


@router.delete("/{coffee_id}")
def delete_coffee(coffee_id: int, session: Session = Depends(get_session)) -> dict:
    """Delete a coffee log entry."""
    coffee = session.get(CoffeeLog, coffee_id)
    if not coffee:
        raise HTTPException(status_code=404, detail="Coffee log not found")
    session.delete(coffee)
    session.commit()
    return {"ok": True}
