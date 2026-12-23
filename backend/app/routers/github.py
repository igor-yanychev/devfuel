from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from ..config import settings
from ..database import get_session
from ..models.commit import GitHubCommit, GitHubCommitPublic
from ..services.github_sync import GitHubSyncError, sync_commits

router = APIRouter(prefix="/api/github", tags=["github"])


@router.post("/sync")
def sync_github_commits(
    days: int = Query(default=90, ge=1, le=365),
    repo: Optional[str] = None,
    session: Session = Depends(get_session),
) -> dict:
    """Sync commits from GitHub for the configured user."""
    since = datetime.now(tz=timezone.utc) - timedelta(days=days)
    try:
        count = sync_commits(
            session=session,
            token=settings.GITHUB_TOKEN,
            username=settings.GITHUB_USERNAME,
            repo=repo,
            since=since,
        )
    except GitHubSyncError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return {"synced": count}


@router.get("/commits", response_model=list[GitHubCommitPublic])
def list_commits(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[GitHubCommit]:
    """List GitHub commits with pagination, newest first."""
    statement = (
        select(GitHubCommit)
        .order_by(GitHubCommit.committed_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return session.exec(statement).all()
