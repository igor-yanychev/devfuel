from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlmodel import Session, SQLModel, select

from .database import engine, get_session
from .routers import coffee_router, github_router, gym_router, stats_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup."""
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(title="DevFuel API", lifespan=lifespan)

app.include_router(coffee_router)
app.include_router(github_router)
app.include_router(gym_router)
app.include_router(stats_router)


@app.get("/health", tags=["health"])
def health(session: Session = Depends(get_session)) -> dict:
    """Check that the API is up and the database answers."""
    session.exec(select(1)).one()
    return {"status": "ok"}
