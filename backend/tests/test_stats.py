"""Tests for the stats API endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models.coffee import CoffeeLog
from app.models.gym import GymSession


# ---------------------------------------------------------------------------
# /api/stats/daily
# ---------------------------------------------------------------------------


class TestDailyStats:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/stats/daily")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_aggregation_with_empty_days(self, session: Session, client: TestClient):
        """Two coffees on day-1, one gym on day-3 → day-2 is zeroed."""
        base = datetime(2024, 6, 10, 12, 0, 0)  # naive UTC
        session.add(
            CoffeeLog(
                drink_type="espresso",
                size_ml=30,
                caffeine_mg=80,
                logged_at=base,
            )
        )
        session.add(
            CoffeeLog(
                drink_type="latte",
                size_ml=250,
                caffeine_mg=120,
                logged_at=base,
            )
        )
        session.add(
            GymSession(
                activity_type="run",
                duration_minutes=45,
                logged_at=base + timedelta(days=2),
            )
        )
        session.commit()

        resp = client.get("/api/stats/daily")
        assert resp.status_code == 200
        data = resp.json()

        # Find the rows by date strings (the endpoint fills empty days)
        by_date = {row["date"]: row for row in data}

        # Determine the local dates for the entries
        from app.routers.stats import _to_local_date

        coffee_day = _to_local_date(base).isoformat()
        gym_day = _to_local_date(base + timedelta(days=2)).isoformat()
        middle_day = (_to_local_date(base) + timedelta(days=1)).isoformat()

        assert by_date[coffee_day]["total_caffeine_mg"] == 200
        assert by_date[coffee_day]["coffee_count"] == 2
        assert by_date[middle_day]["total_caffeine_mg"] == 0
        assert by_date[middle_day]["coffee_count"] == 0
        assert by_date[gym_day]["gym_minutes"] == 45
        assert by_date[gym_day]["gym_count"] == 1

    def test_timezone_edge_case(self, session: Session, client: TestClient):
        """Entry at yesterday 23:30 UTC — expected day computed with astimezone()."""
        yesterday_utc = datetime.now(timezone.utc).replace(
            hour=23,
            minute=30,
            second=0,
            microsecond=0,
        ) - timedelta(days=1)
        naive_utc = yesterday_utc.replace(tzinfo=None)

        session.add(
            CoffeeLog(
                drink_type="drip",
                size_ml=350,
                caffeine_mg=150,
                logged_at=naive_utc,
            )
        )
        session.commit()

        # Compute expected local date the same way the production code does
        expected_date = yesterday_utc.astimezone().date()

        resp = client.get("/api/stats/daily")
        data = resp.json()
        dates = [row["date"] for row in data]
        assert expected_date.isoformat() in dates

    def test_null_caffeine_mg(self, session: Session, client: TestClient):
        """Coffee with caffeine_mg=None should contribute 0 to total."""
        session.add(
            CoffeeLog(
                drink_type="decaf",
                size_ml=250,
                caffeine_mg=None,
                logged_at=datetime(2024, 6, 10, 12, 0, 0),
            )
        )
        session.commit()

        resp = client.get("/api/stats/daily")
        data = resp.json()
        assert len(data) >= 1
        # Find the row for our coffee
        from app.routers.stats import _to_local_date

        d = _to_local_date(datetime(2024, 6, 10, 12, 0, 0)).isoformat()
        row = next(r for r in data if r["date"] == d)
        assert row["total_caffeine_mg"] == 0
        assert row["coffee_count"] == 1


# ---------------------------------------------------------------------------
# /api/stats/correlation
# ---------------------------------------------------------------------------


class TestCorrelation:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/stats/correlation")
        assert resp.status_code == 200
        data = resp.json()
        assert data["pearson_r"] is None
        assert data["days_used"] == 0

    def test_basic_correlation(self, session: Session, client: TestClient):
        """10 days of data with positive trend → non-null pearson_r."""
        base = datetime(2024, 1, 1, 12, 0, 0)
        for i in range(10):
            dt = base + timedelta(days=i)
            session.add(
                CoffeeLog(
                    drink_type="coffee",
                    size_ml=250,
                    caffeine_mg=100 + i * 20,
                    logged_at=dt,
                )
            )
            session.add(
                GymSession(
                    activity_type="run",
                    duration_minutes=30 + i * 5,
                    logged_at=dt,
                )
            )
        session.commit()

        resp = client.get("/api/stats/correlation")
        data = resp.json()
        assert data["pearson_r"] is not None
        assert data["pearson_r"] > 0
        assert data["days_used"] >= 7

    def test_null_fewer_than_7_days(self, session: Session, client: TestClient):
        """Fewer than 7 days → pearson_r is None."""
        base = datetime(2024, 1, 1, 12, 0, 0)
        for i in range(3):
            dt = base + timedelta(days=i)
            session.add(
                CoffeeLog(
                    drink_type="coffee",
                    size_ml=250,
                    caffeine_mg=100,
                    logged_at=dt,
                )
            )
            session.add(
                GymSession(
                    activity_type="run",
                    duration_minutes=30,
                    logged_at=dt,
                )
            )
        session.commit()

        resp = client.get("/api/stats/correlation")
        data = resp.json()
        assert data["pearson_r"] is None
        assert data["days_used"] < 7

    def test_null_constant_series(self, session: Session, client: TestClient):
        """Constant caffeine and gym → pearson_r is None (no variance)."""
        base = datetime(2024, 1, 1, 12, 0, 0)
        for i in range(10):
            dt = base + timedelta(days=i)
            session.add(
                CoffeeLog(
                    drink_type="coffee",
                    size_ml=250,
                    caffeine_mg=100,
                    logged_at=dt,
                )
            )
            session.add(
                GymSession(
                    activity_type="run",
                    duration_minutes=30,
                    logged_at=dt,
                )
            )
        session.commit()

        resp = client.get("/api/stats/correlation")
        data = resp.json()
        assert data["pearson_r"] is None
        assert data["days_used"] == 10
