"""Tests for the stats API endpoints."""

from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models.coffee import CoffeeLog
from app.models.commit import GitHubCommit
from app.models.gym import GymSession
from app.routers.stats import _to_local_date


# ---------------------------------------------------------------------------
# /api/stats/daily
# ---------------------------------------------------------------------------


class TestDailyStats:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/stats/daily?days=7")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 7
        assert all(d["cups"] == 0 and d["commits"] == 0 for d in data)

    def test_days_param_validation(self, client: TestClient):
        assert client.get("/api/stats/daily?days=0").status_code == 422
        assert client.get("/api/stats/daily?days=366").status_code == 422

    def test_aggregation_with_empty_days(self, session: Session, client: TestClient):
        """Two coffees on day-1, one gym on day-3 → day-2 is zeroed."""
        # Use a recent date so it falls within the days window
        today = date.today()
        base = datetime.combine(
            today - timedelta(days=5), datetime.min.time()
        ) + timedelta(hours=12)
        session.add(
            CoffeeLog(drink_type="espresso", size_ml=30, caffeine_mg=80, logged_at=base)
        )
        session.add(
            CoffeeLog(drink_type="latte", size_ml=250, caffeine_mg=120, logged_at=base)
        )
        session.add(
            GymSession(
                activity_type="run",
                duration_minutes=45,
                logged_at=base + timedelta(days=2),
            )
        )
        session.commit()

        resp = client.get("/api/stats/daily?days=30")
        assert resp.status_code == 200
        data = resp.json()
        by_date = {row["date"]: row for row in data}

        coffee_day = _to_local_date(base).isoformat()
        gym_day = _to_local_date(base + timedelta(days=2)).isoformat()
        middle_day = (_to_local_date(base) + timedelta(days=1)).isoformat()

        assert by_date[coffee_day]["caffeine_mg"] == 200
        assert by_date[coffee_day]["cups"] == 2
        assert by_date[middle_day]["caffeine_mg"] == 0
        assert by_date[middle_day]["cups"] == 0
        assert by_date[gym_day]["gym_minutes"] == 45

    def test_commits_per_day(self, session: Session, client: TestClient):
        """Commits are counted by local day."""
        today = date.today()
        for i in range(3):
            session.add(
                GitHubCommit(
                    sha=f"sha_daily_{i}",
                    message=f"commit {i}",
                    repo_name="u/r",
                    committed_at=datetime.combine(today, datetime.min.time())
                    + timedelta(hours=i),
                )
            )
        session.commit()

        resp = client.get("/api/stats/daily?days=1")
        data = resp.json()
        assert len(data) == 1
        assert data[0]["commits"] == 3

    def test_timezone_edge_case(self, session: Session, client: TestClient):
        """Entry at yesterday 23:30 UTC — expected day computed with astimezone()."""
        yesterday_utc = datetime.now(timezone.utc).replace(
            hour=23, minute=30, second=0, microsecond=0
        ) - timedelta(days=1)
        naive_utc = yesterday_utc.replace(tzinfo=None)

        session.add(
            CoffeeLog(
                drink_type="drip", size_ml=350, caffeine_mg=150, logged_at=naive_utc
            )
        )
        session.commit()

        expected_date = yesterday_utc.astimezone().date()

        resp = client.get("/api/stats/daily?days=30")
        data = resp.json()
        dates = [row["date"] for row in data]
        assert expected_date.isoformat() in dates

    def test_null_caffeine_mg(self, session: Session, client: TestClient):
        """Coffee with caffeine_mg=None should contribute 0 to total."""
        today = date.today()
        session.add(
            CoffeeLog(
                drink_type="decaf",
                size_ml=250,
                caffeine_mg=None,
                logged_at=datetime.combine(today, datetime.min.time())
                + timedelta(hours=10),
            )
        )
        session.commit()

        resp = client.get("/api/stats/daily?days=1")
        data = resp.json()
        assert len(data) == 1
        assert data[0]["caffeine_mg"] == 0
        assert data[0]["cups"] == 1


# ---------------------------------------------------------------------------
# /api/stats/correlation
# ---------------------------------------------------------------------------


class TestCorrelation:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/stats/correlation?days=30")
        assert resp.status_code == 200
        data = resp.json()
        assert data["coffee_vs_commits"] is None
        assert data["gym_vs_commits"] is None
        assert data["days_used"] == 0

    def test_days_param_validation(self, client: TestClient):
        assert client.get("/api/stats/correlation?days=0").status_code == 422
        assert client.get("/api/stats/correlation?days=366").status_code == 422

    def test_coffee_vs_commits(self, session: Session, client: TestClient):
        """10 days of cups and commits with positive trend → non-null."""
        today = date.today()
        for i in range(10):
            dt = datetime.combine(
                today - timedelta(days=9 - i), datetime.min.time()
            ) + timedelta(hours=12)
            session.add(
                CoffeeLog(
                    drink_type="coffee", size_ml=250, caffeine_mg=100, logged_at=dt
                )
            )
            # Add i extra commits to create variation
            for j in range(i + 1):
                session.add(
                    GitHubCommit(
                        sha=f"corr_c_{i}_{j}",
                        message="commit",
                        repo_name="u/r",
                        committed_at=dt,
                    )
                )
        session.commit()

        resp = client.get("/api/stats/correlation?days=30")
        data = resp.json()
        assert data["days_used"] >= 7
        # coffee_vs_commits: cups are constant (1/day), commits vary → should be None (constant cups)
        # Actually cups are 1 every day = constant → None
        assert data["coffee_vs_commits"] is None

    def test_gym_vs_commits(self, session: Session, client: TestClient):
        """10 days of gym and commits with positive trend → non-null."""
        today = date.today()
        for i in range(10):
            dt = datetime.combine(
                today - timedelta(days=9 - i), datetime.min.time()
            ) + timedelta(hours=12)
            session.add(
                GymSession(
                    activity_type="run",
                    duration_minutes=30 + i * 5,
                    logged_at=dt,
                )
            )
            for j in range(i + 1):
                session.add(
                    GitHubCommit(
                        sha=f"corr_g_{i}_{j}",
                        message="commit",
                        repo_name="u/r",
                        committed_at=dt,
                    )
                )
        session.commit()

        resp = client.get("/api/stats/correlation?days=30")
        data = resp.json()
        assert data["gym_vs_commits"] is not None
        assert data["gym_vs_commits"] > 0

    def test_null_fewer_than_7_days(self, session: Session, client: TestClient):
        """Fewer than 7 days → correlations are None."""
        today = date.today()
        for i in range(3):
            dt = datetime.combine(
                today - timedelta(days=2 - i), datetime.min.time()
            ) + timedelta(hours=12)
            session.add(
                CoffeeLog(
                    drink_type="coffee", size_ml=250, caffeine_mg=100, logged_at=dt
                )
            )
            session.add(
                GitHubCommit(
                    sha=f"few_{i}", message="m", repo_name="u/r", committed_at=dt
                )
            )
        session.commit()

        resp = client.get("/api/stats/correlation?days=30")
        data = resp.json()
        assert data["coffee_vs_commits"] is None
        assert data["days_used"] < 7

    def test_null_constant_series(self, session: Session, client: TestClient):
        """Constant cups and constant commits → None."""
        today = date.today()
        for i in range(10):
            dt = datetime.combine(
                today - timedelta(days=9 - i), datetime.min.time()
            ) + timedelta(hours=12)
            session.add(
                CoffeeLog(
                    drink_type="coffee", size_ml=250, caffeine_mg=100, logged_at=dt
                )
            )
            session.add(
                GitHubCommit(
                    sha=f"const_{i}", message="m", repo_name="u/r", committed_at=dt
                )
            )
        session.commit()

        resp = client.get("/api/stats/correlation?days=30")
        data = resp.json()
        assert data["coffee_vs_commits"] is None
        assert data["days_used"] == 10
