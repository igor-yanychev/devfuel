"""Tests for GitHub sync service and API endpoints."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from sqlmodel import select

from app.models.commit import GitHubCommit
from app.services.github_sync import GitHubSyncError, sync_commits


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_mock_commit(
    sha: str, message: str, repo_name: str, date: datetime
) -> MagicMock:
    """Return a mock that quacks like a PyGithub Commit."""
    commit = MagicMock()
    commit.sha = sha
    commit.commit.message = message
    commit.commit.author.date = date
    commit.html_url = f"https://github.com/{repo_name}/commit/{sha}"
    return commit


def _make_mock_repo(full_name: str, commits=None, raise_on_iter=None):
    """Return a mock that quacks like a PyGithub Repository."""
    repo = MagicMock()
    repo.full_name = full_name

    if raise_on_iter is not None:
        # Simulate exception raised while iterating commits (e.g. 409 empty repo)
        paginated = MagicMock()
        paginated.__iter__ = MagicMock(side_effect=raise_on_iter)
        repo.get_commits.return_value = paginated
    else:
        repo.get_commits.return_value = commits or []

    return repo


# ---------------------------------------------------------------------------
# sync_commits unit tests
# ---------------------------------------------------------------------------


class TestSyncCommitsSuccess:
    """Happy-path sync."""

    @patch("app.services.github_sync.Github")
    def test_sync_new_commits(self, MockGithub, session: Session):
        g = MockGithub.return_value
        dt = datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        commits = [
            _make_mock_commit("aaa", "first commit", "user/repo", dt),
            _make_mock_commit("bbb", "second commit", "user/repo", dt),
        ]
        repo = _make_mock_repo("user/repo", commits=commits)
        g.get_user.return_value.get_repos.return_value = [repo]

        count = sync_commits(session, token="tok", username="user")

        assert count == 2
        stored = session.exec(select(GitHubCommit)).all()
        assert len(stored) == 2
        assert {c.sha for c in stored} == {"aaa", "bbb"}


class TestSyncCommitsDuplicates:
    """Duplicate commits are skipped."""

    @patch("app.services.github_sync.Github")
    def test_duplicate_skipped(self, MockGithub, session: Session):
        g = MockGithub.return_value
        dt = datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc)

        # Pre-insert a commit
        existing = GitHubCommit(
            sha="aaa",
            message="existing",
            repo_name="user/repo",
            committed_at=dt.replace(tzinfo=None),
            url="https://example.com",
        )
        session.add(existing)
        session.commit()

        commits = [
            _make_mock_commit("aaa", "existing", "user/repo", dt),
            _make_mock_commit("bbb", "new commit", "user/repo", dt),
        ]
        repo = _make_mock_repo("user/repo", commits=commits)
        g.get_user.return_value.get_repos.return_value = [repo]

        count = sync_commits(session, token="tok", username="user")

        assert count == 1  # only the new one


class TestSyncEmptyRepo409:
    """Empty repo raises 409 while iterating — should be skipped."""

    @patch("app.services.github_sync.Github")
    def test_empty_repo_skipped(self, MockGithub, session: Session):
        from github.GithubException import GithubException

        g = MockGithub.return_value
        exc = GithubException(409, {"message": "Git Repository is empty."}, None)
        repo = _make_mock_repo("user/empty", raise_on_iter=exc)
        g.get_user.return_value.get_repos.return_value = [repo]

        count = sync_commits(session, token="tok", username="user")
        assert count == 0

    @patch("app.services.github_sync.Github")
    def test_empty_repo_skipped_others_synced(self, MockGithub, session: Session):
        """Empty repo is skipped but other repos are still synced."""
        from github.GithubException import GithubException

        g = MockGithub.return_value
        dt = datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        exc = GithubException(409, {"message": "Git Repository is empty."}, None)
        empty_repo = _make_mock_repo("user/empty", raise_on_iter=exc)
        good_repo = _make_mock_repo(
            "user/good",
            commits=[_make_mock_commit("ccc", "msg", "user/good", dt)],
        )
        g.get_user.return_value.get_repos.return_value = [empty_repo, good_repo]

        count = sync_commits(session, token="tok", username="user")
        assert count == 1


class TestSyncNotFound:
    """Unknown repo/user → 404."""

    @patch("app.services.github_sync.Github")
    def test_unknown_object(self, MockGithub, session: Session):
        from github.GithubException import UnknownObjectException

        g = MockGithub.return_value
        g.get_user.return_value.get_repos.side_effect = UnknownObjectException(
            404,
            {"message": "Not Found"},
            None,
        )

        with pytest.raises(GitHubSyncError) as exc_info:
            sync_commits(session, token="tok", username="ghost")
        assert exc_info.value.status_code == 404


class TestSyncBadCredentials:
    """Invalid token → 401."""

    @patch("app.services.github_sync.Github")
    def test_bad_creds(self, MockGithub, session: Session):
        from github.GithubException import BadCredentialsException

        g = MockGithub.return_value
        g.get_user.return_value.get_repos.side_effect = BadCredentialsException(
            401,
            {"message": "Bad credentials"},
            None,
        )

        with pytest.raises(GitHubSyncError) as exc_info:
            sync_commits(session, token="bad", username="user")
        assert exc_info.value.status_code == 401


class TestSyncRateLimit:
    """Rate limit → 429 with reset time."""

    @patch("app.services.github_sync.Github")
    def test_rate_limit(self, MockGithub, session: Session):
        from github.GithubException import RateLimitExceededException

        g = MockGithub.return_value
        g.get_user.return_value.get_repos.side_effect = RateLimitExceededException(
            429,
            {"message": "rate limit"},
            None,
        )
        reset_dt = datetime(2024, 7, 1, 0, 0, 0)
        g.get_rate_limit.return_value.resources.core.reset = reset_dt

        with pytest.raises(GitHubSyncError) as exc_info:
            sync_commits(session, token="tok", username="user")
        assert exc_info.value.status_code == 429
        assert reset_dt.isoformat() in exc_info.value.message


class TestSyncNoToken:
    """Missing token → 503."""

    def test_no_token(self, session: Session):
        with pytest.raises(GitHubSyncError) as exc_info:
            sync_commits(session, token="", username="user")
        assert exc_info.value.status_code == 503


class TestSyncNoUsername:
    """Missing username → 503."""

    def test_no_username(self, session: Session):
        with pytest.raises(GitHubSyncError) as exc_info:
            sync_commits(session, token="tok", username="")
        assert exc_info.value.status_code == 503


# ---------------------------------------------------------------------------
# API endpoint tests
# ---------------------------------------------------------------------------


class TestSyncEndpoint:
    """POST /api/github/sync endpoint."""

    @patch("app.routers.github.sync_commits")
    @patch("app.routers.github.settings")
    def test_sync_endpoint_success(self, mock_settings, mock_sync, client: TestClient):
        mock_settings.GITHUB_TOKEN = "tok"
        mock_settings.GITHUB_USERNAME = "user"
        mock_sync.return_value = 5

        resp = client.post("/api/github/sync?days=30")
        assert resp.status_code == 200
        assert resp.json() == {"synced": 5}

    @patch("app.routers.github.sync_commits")
    @patch("app.routers.github.settings")
    def test_sync_endpoint_error(self, mock_settings, mock_sync, client: TestClient):
        mock_settings.GITHUB_TOKEN = "tok"
        mock_settings.GITHUB_USERNAME = "user"
        mock_sync.side_effect = GitHubSyncError("bad", status_code=401)

        resp = client.post("/api/github/sync")
        assert resp.status_code == 401


class TestSyncDaysLimit:
    """POST /api/github/sync days parameter validation."""

    def test_days_too_large(self, client: TestClient):
        resp = client.post("/api/github/sync?days=99999999")
        assert resp.status_code == 422

    def test_days_zero(self, client: TestClient):
        resp = client.post("/api/github/sync?days=0")
        assert resp.status_code == 422


class TestCommitsPagination:
    """GET /api/github/commits pagination."""

    def test_pagination(self, session: Session, client: TestClient):
        # Insert 5 commits
        for i in range(5):
            session.add(
                GitHubCommit(
                    sha=f"sha{i}",
                    message=f"msg{i}",
                    repo_name="u/r",
                    committed_at=datetime(2024, 6, 1, i, 0, 0),
                )
            )
        session.commit()

        resp = client.get("/api/github/commits?offset=0&limit=2")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        # newest first
        assert data[0]["sha"] == "sha4"
        assert data[1]["sha"] == "sha3"

        resp2 = client.get("/api/github/commits?offset=2&limit=2")
        data2 = resp2.json()
        assert len(data2) == 2
        assert data2[0]["sha"] == "sha2"
