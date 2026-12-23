"""Frontend tests using Streamlit AppTest with mocked API."""

from pathlib import Path
from unittest.mock import patch

from requests.exceptions import ConnectionError as ReqConnectionError
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")

# Sample API responses
SAMPLE_COFFEES = [
    {
        "id": 1,
        "drink_type": "Espresso",
        "size_ml": 250,
        "caffeine_mg": 80,
        "notes": None,
        "logged_at": "2025-01-15T10:00:00",
    },
]

SAMPLE_GYM_SESSIONS = [
    {
        "id": 1,
        "activity_type": "Weights",
        "duration_minutes": 60,
        "intensity": "medium",
        "notes": None,
        "logged_at": "2025-01-15T08:00:00",
    },
]

SAMPLE_DAILY_STATS = [
    {
        "date": "2025-01-15",
        "cups": 2,
        "caffeine_mg": 160,
        "gym_minutes": 60,
        "commits": 5,
    },
]

SAMPLE_CORRELATION = {
    "days_used": 10,
    "coffee_vs_commits": 0.65,
    "gym_vs_commits": 0.42,
}


def _mock_api_success():
    """Return a dict of patches for a successful API scenario."""
    return {
        "api.list_coffees": SAMPLE_COFFEES,
        "api.list_gym_sessions": SAMPLE_GYM_SESSIONS,
        "api.get_daily_stats": SAMPLE_DAILY_STATS,
        "api.get_correlation": SAMPLE_CORRELATION,
    }


def _mock_api_empty():
    """Return a dict of patches for empty API responses."""
    return {
        "api.list_coffees": [],
        "api.list_gym_sessions": [],
        "api.get_daily_stats": [],
        "api.get_correlation": {"days_used": 0, "coffee_vs_commits": None, "gym_vs_commits": None},
    }


def _run_app(mocks: dict) -> AppTest:
    """Run the app with the given mocked return values."""
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    patchers = [patch(target, return_value=rv) for target, rv in mocks.items()]
    for p in patchers:
        p.start()
    try:
        at.run()
    finally:
        for p in patchers:
            p.stop()
    return at


class TestAppWithData:
    """Test that the app loads correctly with data."""

    def test_app_loads(self):
        at = _run_app(_mock_api_success())
        assert not at.exception, f"App raised an exception: {at.exception}"

    def test_title_displayed(self):
        at = _run_app(_mock_api_success())
        assert any("DevFuel" in str(t.value) for t in at.title)

    def test_tabs_exist(self):
        at = _run_app(_mock_api_success())
        tab_labels = [t.label for t in at.tabs]
        assert "Dashboard" in tab_labels
        assert "Coffee" in tab_labels
        assert "Gym" in tab_labels

    def test_metrics_displayed(self):
        at = _run_app(_mock_api_success())
        metric_labels = [m.label for m in at.metric]
        assert any("Cups" in label for label in metric_labels)
        assert any("Caffeine" in label for label in metric_labels)
        assert any("Commits" in label for label in metric_labels)


class TestAppNoData:
    """Test that the app handles empty responses gracefully."""

    def test_app_loads_with_no_data(self):
        at = _run_app(_mock_api_empty())
        assert not at.exception, f"App raised an exception: {at.exception}"

    def test_info_message_shown(self):
        at = _run_app(_mock_api_empty())
        info_texts = [i.value for i in at.info]
        assert any("No data" in t or "not enough" in t.lower() or "Need" in t for t in info_texts)


class TestAppAPIDown:
    """Test that the app handles API connection errors."""

    def test_app_handles_connection_error(self):
        error_mocks = {
            "api.list_coffees": ReqConnectionError("Connection refused"),
            "api.list_gym_sessions": ReqConnectionError("Connection refused"),
            "api.get_daily_stats": ReqConnectionError("Connection refused"),
            "api.get_correlation": ReqConnectionError("Connection refused"),
        }
        at = AppTest.from_file(APP_PATH, default_timeout=30)
        patchers = []
        for target, exc in error_mocks.items():
            p = patch(target, side_effect=exc)
            patchers.append(p)
            p.start()
        try:
            at.run()
        finally:
            for p in patchers:
                p.stop()
        assert not at.exception, f"App crashed on connection error: {at.exception}"
        # Should show error messages
        error_texts = [e.value for e in at.error]
        assert len(error_texts) > 0, "Expected error messages when API is down"


class TestAddCoffee:
    """Test that a new entry shows up on the dashboard right away."""

    def test_dashboard_counts_new_coffee(self):
        day = {"date": "2025-01-15", "cups": 0, "caffeine_mg": 0, "gym_minutes": 0, "commits": 0}

        def add_coffee(**kwargs):
            day["cups"] += 1

        mocks = {**_mock_api_empty(), "api.get_daily_stats": [day]}
        patchers = [patch(target, return_value=rv) for target, rv in mocks.items()]
        patchers.append(patch("api.create_coffee", side_effect=add_coffee))
        for p in patchers:
            p.start()
        try:
            at = AppTest.from_file(APP_PATH, default_timeout=30).run()
            next(b for b in at.button if b.label == "Add ☕").click().run()
        finally:
            for p in patchers:
                p.stop()

        cups = next(m for m in at.metric if "Cups" in m.label)
        assert cups.value == "1"
        assert at.toast[0].value == "Coffee logged!"
