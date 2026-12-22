"""GitHub commit sync service using PyGithub."""

from datetime import datetime
from typing import Optional

from github import Auth, Github
from github.GithubException import BadCredentialsException, RateLimitExceededException
from sqlmodel import Session, select

from ..models.commit import GitHubCommit


class GitHubSyncError(Exception):
    """Base error for GitHub sync operations."""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


def sync_commits(
    session: Session,
    token: str,
    username: str,
    repo: Optional[str] = None,
    since: Optional[datetime] = None,
) -> int:
    """Fetch commits from GitHub and store them in the database.

    Args:
        session: SQLModel database session.
        token: GitHub personal access token.
        username: GitHub username whose commits to fetch.
        repo: Optional specific repo name (owner/repo). If None, fetches
            from all public repos of the user.
        since: Optional datetime to fetch commits after. Defaults to None
            (fetch all available commits).

    Returns:
        Number of new commits synced.

    Raises:
        GitHubSyncError: On authentication, rate limit, or configuration errors.
    """
    if not token:
        raise GitHubSyncError(
            "GITHUB_TOKEN is not configured. Set it in your .env file.",
            status_code=503,
        )

    auth = Auth.Token(token)
    g = Github(auth=auth)
    synced_count = 0

    try:
        if repo:
            repos = [g.get_repo(repo)]
        else:
            repos = list(g.get_user(username).get_repos())

        for gh_repo in repos:
            kwargs: dict = {"author": username}
            if since:
                kwargs["since"] = since

            commits = gh_repo.get_commits(**kwargs)

            for commit in commits:
                # Check if commit already exists (deduplication by SHA)
                existing = session.exec(
                    select(GitHubCommit).where(GitHubCommit.sha == commit.sha)
                ).first()
                if existing:
                    continue

                db_commit = GitHubCommit(
                    sha=commit.sha,
                    message=commit.commit.message.split("\n")[0],
                    repo_name=gh_repo.full_name,
                    committed_at=commit.commit.author.date,
                    url=commit.html_url,
                )
                session.add(db_commit)
                synced_count += 1

        session.commit()

    except BadCredentialsException:
        raise GitHubSyncError(
            "Invalid GitHub token. Check your GITHUB_TOKEN.",
            status_code=401,
        )
    except RateLimitExceededException:
        reset_time = g.get_rate_limit().core.reset
        raise GitHubSyncError(
            f"GitHub API rate limit exceeded. Resets at {reset_time.isoformat()}.",
            status_code=429,
        )
    finally:
        g.close()

    return synced_count
