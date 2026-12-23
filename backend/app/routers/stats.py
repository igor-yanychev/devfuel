from collections import defaultdict
from datetime import date, datetime, timezone
from statistics import correlation
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from ..database import get_session
from ..models.coffee import CoffeeLog
from ..models.gym import GymSession

router = APIRouter(prefix="/api/stats", tags=["stats"])


class DailyStat(BaseModel):
    date: date
    total_caffeine_mg: int
    coffee_count: int
    gym_minutes: int
    gym_count: int


class CorrelationResponse(BaseModel):
    pearson_r: Optional[float]
    days_used: int


def _to_local_date(dt: datetime) -> date:
    """Convert naive-UTC datetime to local date."""
    return dt.replace(tzinfo=timezone.utc).astimezone().date()


@router.get("/daily", response_model=list[DailyStat])
def daily_stats(session: Session = Depends(get_session)) -> list[DailyStat]:
    """Daily aggregated stats, oldest first, today inclusive, empty days filled."""
    coffees = session.exec(select(CoffeeLog)).all()
    gyms = session.exec(select(GymSession)).all()

    caffeine_by_day: dict[date, int] = defaultdict(int)
    coffee_count_by_day: dict[date, int] = defaultdict(int)
    gym_minutes_by_day: dict[date, int] = defaultdict(int)
    gym_count_by_day: dict[date, int] = defaultdict(int)

    all_dates: set[date] = set()

    for c in coffees:
        d = _to_local_date(c.logged_at)
        all_dates.add(d)
        caffeine_by_day[d] += c.caffeine_mg if c.caffeine_mg is not None else 0
        coffee_count_by_day[d] += 1

    for g in gyms:
        d = _to_local_date(g.logged_at)
        all_dates.add(d)
        gym_minutes_by_day[d] += g.duration_minutes
        gym_count_by_day[d] += 1

    if not all_dates:
        return []

    today = date.today()
    all_dates.add(today)
    start = min(all_dates)
    end = max(all_dates)

    result: list[DailyStat] = []
    current = start
    from datetime import timedelta

    while current <= end:
        result.append(
            DailyStat(
                date=current,
                total_caffeine_mg=caffeine_by_day[current],
                coffee_count=coffee_count_by_day[current],
                gym_minutes=gym_minutes_by_day[current],
                gym_count=gym_count_by_day[current],
            )
        )
        current += timedelta(days=1)

    return result


@router.get("/correlation", response_model=CorrelationResponse)
def correlation_stats(
    session: Session = Depends(get_session),
) -> CorrelationResponse:
    """Pearson correlation between daily caffeine and gym minutes."""
    coffees = session.exec(select(CoffeeLog)).all()
    gyms = session.exec(select(GymSession)).all()

    if not coffees and not gyms:
        return CorrelationResponse(pearson_r=None, days_used=0)

    caffeine_by_day: dict[date, int] = defaultdict(int)
    gym_minutes_by_day: dict[date, int] = defaultdict(int)

    coffee_dates: set[date] = set()
    gym_dates: set[date] = set()

    for c in coffees:
        d = _to_local_date(c.logged_at)
        coffee_dates.add(d)
        caffeine_by_day[d] += c.caffeine_mg if c.caffeine_mg is not None else 0

    for g in gyms:
        d = _to_local_date(g.logged_at)
        gym_dates.add(d)
        gym_minutes_by_day[d] += g.duration_minutes

    # Ignore days before the first coffee or gym entry
    if not coffee_dates or not gym_dates:
        return CorrelationResponse(pearson_r=None, days_used=0)

    start = max(min(coffee_dates), min(gym_dates))
    end = max(max(coffee_dates), max(gym_dates))

    from datetime import timedelta

    caff_values: list[float] = []
    gym_values: list[float] = []
    current = start
    while current <= end:
        caff_values.append(float(caffeine_by_day[current]))
        gym_values.append(float(gym_minutes_by_day[current]))
        current += timedelta(days=1)

    days_used = len(caff_values)

    if days_used < 7:
        return CorrelationResponse(pearson_r=None, days_used=days_used)

    # Check for constant series
    if len(set(caff_values)) <= 1 or len(set(gym_values)) <= 1:
        return CorrelationResponse(pearson_r=None, days_used=days_used)

    pearson_r = correlation(caff_values, gym_values)
    return CorrelationResponse(pearson_r=round(pearson_r, 4), days_used=days_used)
