from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from ..database import get_session
from ..models.gym import (
    GymSession,
    GymSessionCreate,
    GymSessionPublic,
    GymSessionUpdate,
)

router = APIRouter(prefix="/api/gym", tags=["gym"])


@router.post("/", response_model=GymSessionPublic, status_code=201)
def create_gym_session(
    gym_session: GymSessionCreate, session: Session = Depends(get_session)
) -> GymSession:
    """Create a new gym session entry."""
    db_gym_session = GymSession.model_validate(gym_session)
    session.add(db_gym_session)
    session.commit()
    session.refresh(db_gym_session)
    return db_gym_session


@router.get("/", response_model=list[GymSessionPublic])
def list_gym_sessions(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[GymSession]:
    """List gym session entries with pagination."""
    statement = (
        select(GymSession)
        .order_by(GymSession.logged_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return session.exec(statement).all()


@router.get("/{gym_id}", response_model=GymSessionPublic)
def get_gym_session(gym_id: int, session: Session = Depends(get_session)) -> GymSession:
    """Get a single gym session entry by ID."""
    gym_session = session.get(GymSession, gym_id)
    if not gym_session:
        raise HTTPException(status_code=404, detail="Gym session not found")
    return gym_session


@router.patch("/{gym_id}", response_model=GymSessionPublic)
def update_gym_session(
    gym_id: int,
    gym_update: GymSessionUpdate,
    session: Session = Depends(get_session),
) -> GymSession:
    """Update a gym session entry (partial update)."""
    gym_session = session.get(GymSession, gym_id)
    if not gym_session:
        raise HTTPException(status_code=404, detail="Gym session not found")
    update_data = gym_update.model_dump(exclude_unset=True)
    for field in ("activity_type", "duration_minutes", "logged_at"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")
    gym_session.sqlmodel_update(update_data)
    session.add(gym_session)
    session.commit()
    session.refresh(gym_session)
    return gym_session


@router.delete("/{gym_id}")
def delete_gym_session(gym_id: int, session: Session = Depends(get_session)) -> dict:
    """Delete a gym session entry."""
    gym_session = session.get(GymSession, gym_id)
    if not gym_session:
        raise HTTPException(status_code=404, detail="Gym session not found")
    session.delete(gym_session)
    session.commit()
    return {"ok": True}
