from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


# --- Base: shared fields (never used as table or API response) ---
class GitHubCommitBase(SQLModel):
    sha: str = Field(unique=True)
    message: str
    repo_name: str
    committed_at: datetime
    url: Optional[str] = None


# --- Table: DB model (has table=True, auto id) ---
class GitHubCommit(GitHubCommitBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


# --- Public: output schema (includes id) ---
class GitHubCommitPublic(GitHubCommitBase):
    id: int
