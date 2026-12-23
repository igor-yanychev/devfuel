"""Requests wrapper for the DevFuel backend API."""

import os
from datetime import datetime, timezone

import requests

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
TIMEOUT = 10


def _url(path: str) -> str:
    return f"{API_URL}{path}"


def _utc_to_local(iso_str: str) -> datetime:
    """Parse an ISO datetime string from the API (naive UTC) and convert to local time."""
    dt = datetime.fromisoformat(iso_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone()


# --- Coffee ---


def list_coffees(offset: int = 0, limit: int = 50) -> list[dict]:
    resp = requests.get(
        _url("/api/coffee/"), params={"offset": offset, "limit": limit}, timeout=TIMEOUT
    )
    resp.raise_for_status()
    return resp.json()


def create_coffee(drink_type: str, size_ml: int, caffeine_mg: int | None, notes: str | None, logged_at: str) -> dict:
    payload: dict = {
        "drink_type": drink_type,
        "size_ml": size_ml,
        "logged_at": logged_at,
    }
    if caffeine_mg is not None:
        payload["caffeine_mg"] = caffeine_mg
    if notes:
        payload["notes"] = notes
    resp = requests.post(_url("/api/coffee/"), json=payload, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def delete_coffee(coffee_id: int) -> dict:
    resp = requests.delete(_url(f"/api/coffee/{coffee_id}"), timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


# --- Gym ---


def list_gym_sessions(offset: int = 0, limit: int = 50) -> list[dict]:
    resp = requests.get(
        _url("/api/gym/"), params={"offset": offset, "limit": limit}, timeout=TIMEOUT
    )
    resp.raise_for_status()
    return resp.json()


def create_gym_session(
    activity_type: str,
    duration_minutes: int,
    intensity: str | None,
    notes: str | None,
    logged_at: str,
) -> dict:
    payload: dict = {
        "activity_type": activity_type,
        "duration_minutes": duration_minutes,
        "logged_at": logged_at,
    }
    if intensity:
        payload["intensity"] = intensity
    if notes:
        payload["notes"] = notes
    resp = requests.post(_url("/api/gym/"), json=payload, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def delete_gym_session(gym_id: int) -> dict:
    resp = requests.delete(_url(f"/api/gym/{gym_id}"), timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


# --- GitHub ---


def sync_github(days: int = 90, repo: str | None = None) -> dict:
    params: dict = {"days": days}
    if repo:
        params["repo"] = repo
    resp = requests.post(_url("/api/github/sync"), params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()


def list_commits(offset: int = 0, limit: int = 50) -> list[dict]:
    resp = requests.get(
        _url("/api/github/commits"), params={"offset": offset, "limit": limit}, timeout=TIMEOUT
    )
    resp.raise_for_status()
    return resp.json()


# --- Stats ---


def get_daily_stats(days: int = 30) -> list[dict]:
    resp = requests.get(
        _url("/api/stats/daily"), params={"days": days}, timeout=TIMEOUT
    )
    resp.raise_for_status()
    return resp.json()


def get_correlation(days: int = 30) -> dict:
    resp = requests.get(
        _url("/api/stats/correlation"), params={"days": days}, timeout=TIMEOUT
    )
    resp.raise_for_status()
    return resp.json()
