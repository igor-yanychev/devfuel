from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

from .database import engine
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
