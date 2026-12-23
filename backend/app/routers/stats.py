"""Stats API endpoints: daily aggregation and correlations."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from statistics import StatisticsError, correlation
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlmodel import Session, select

from ..database import get_session
from ..models.coffee import CoffeeLog
from ..models.commit import GitHubCommit
from ..models.gym import GymSession

router = APIRouter(prefix="/api/stats", tags=["stats"])


class DailyStat(BaseModel):
    date: date
    cups: int
    caffeine_mg: int
    gym_minutes: int
    commits: int


class CorrelationResponse(BaseModel):
    days_used: int
    coffee_vs_commits: Optional[float] = None
    gym_vs_commits: Optional[float] = None


def _to_local_date(dt: datetime) -> date:
    """Convert naive-UTC datetime to local date."""
    return dt.replace(tzinfo=timezone.utc).astimezone().date()


def _build_daily_map(
    session: Session, since_date: date, until_date: date
) -> dict[date, DailyStat]:
    """Build a dict of DailyStat keyed by local date, covering the full range."""
    coffees = session.exec(select(CoffeeLog)).all()
    gyms = session.exec(select(GymSession)).all()
    commits = session.exec(select(GitHubCommit)).all()

    cups_by_day: dict[date, int] = defaultdict(int)
    caffeine_by_day: dict[date, int] = defaultdict(int)
    gym_minutes_by_day: dict[date, int] = defaultdict(int)
    commits_by_day: dict[date, int] = defaultdict(int)

    for c in coffees:
        d = _to_local_date(c.logged_at)
        if since_date <= d <= until_date:
            cups_by_day[d] += 1
            caffeine_by_day[d] += c.caffeine_mg if c.caffeine_mg is not None else 0

    for g in gyms:
        d = _to_local_date(g.logged_at)
        if since_date <= d <= until_date:
            gym_minutes_by_day[d] += g.duration_minutes

    for cm in commits:
        d = _to_local_date(cm.committed_at)
        if since_date <= d <= until_date:
            commits_by_day[d] += 1

    result: dict[date, DailyStat] = {}
    current = since_date
    while current <= until_date:
        result[current] = DailyStat(
            date=current,
            cups=cups_by_day[current],
            caffeine_mg=caffeine_by_day[current],
            gym_minutes=gym_minutes_by_day[current],
            commits=commits_by_day[current],
        )
        current += timedelta(days=1)

    return result


def _safe_correlation(x: list[float], y: list[float]) -> Optional[float]:
    """Pearson correlation, returning None for constant series or insufficient data."""
    if len(x) < 7:
        return None
    try:
        return round(correlation(x, y), 4)
    except StatisticsError:
        return None


@router.get("/daily", response_model=list[DailyStat])
def daily_stats(
    days: int = Query(default=30, ge=1, le=365),
    session: Session = Depends(get_session),
) -> list[DailyStat]:
    """Daily aggregated stats, oldest first, exactly `days` rows ending today."""
    today = date.today()
    since_date = today - timedelta(days=days - 1)
    daily_map = _build_daily_map(session, since_date, today)
    return [daily_map[since_date + timedelta(days=i)] for i in range(days)]


@router.get("/correlation", response_model=CorrelationResponse)
def correlation_stats(
    days: int = Query(default=30, ge=1, le=365),
    session: Session = Depends(get_session),
) -> CorrelationResponse:
    """Pearson correlation: cups vs commits, gym_minutes vs commits."""
    today = date.today()
    since_date = today - timedelta(days=days - 1)
    daily_map = _build_daily_map(session, since_date, today)

    # Find first day with coffee or gym entry
    first_entry: Optional[date] = None
    for d in sorted(daily_map):
        stat = daily_map[d]
        if stat.cups > 0 or stat.gym_minutes > 0:
            first_entry = d
            break

    if first_entry is None:
        return CorrelationResponse(days_used=0)

    # Collect series from first_entry onward
    cups_values: list[float] = []
    gym_values: list[float] = []
    commit_values: list[float] = []
    current = first_entry
    while current <= today:
        stat = daily_map[current]
        cups_values.append(float(stat.cups))
        gym_values.append(float(stat.gym_minutes))
        commit_values.append(float(stat.commits))
        current += timedelta(days=1)

    days_used = len(cups_values)

    return CorrelationResponse(
        days_used=days_used,
        coffee_vs_commits=_safe_correlation(cups_values, commit_values),
        gym_vs_commits=_safe_correlation(gym_values, commit_values),
    )
