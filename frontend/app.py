"""DevFuel — Streamlit frontend."""

from datetime import date, datetime, timedelta, timezone

import plotly.graph_objects as go
import streamlit as st
from requests.exceptions import RequestException

import api

st.set_page_config(page_title="DevFuel", page_icon="⚡", layout="wide")
st.title("⚡ DevFuel")

dashboard_tab, coffee_tab, gym_tab = st.tabs(["Dashboard", "Coffee", "Gym"])


def _local_time_str(iso_str: str) -> str:
    """Format an API datetime (naive UTC) as a local time string."""
    local_dt = api._utc_to_local(iso_str)
    return local_dt.strftime("%Y-%m-%d %H:%M")


def _now_local_iso() -> str:
    """Current local time as ISO string with offset for the API."""
    return datetime.now().astimezone().isoformat()


# ── Dashboard ──────────────────────────────────────────────────────────────

with dashboard_tab:
    col_selector, col_sync = st.columns([3, 1])
    with col_selector:
        days = st.selectbox("Period", [7, 30, 90], index=1, key="dash_days")
    with col_sync:
        st.write("")  # spacer
        st.write("")
        if st.button("🔄 Sync GitHub"):
            try:
                result = api.sync_github(days=days)
                st.success(f"Synced {result['synced']} commits")
            except RequestException as exc:
                st.error(f"GitHub sync failed: {exc}")

    # Fetch stats
    try:
        daily_stats = api.get_daily_stats()
        correlation_data = api.get_correlation()
    except RequestException as exc:
        st.error(f"Could not load dashboard data: {exc}")
        daily_stats = []
        correlation_data = {"pearson_r": None, "days_used": 0}

    # Filter to selected period
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    filtered = [d for d in daily_stats if d["date"] >= cutoff]

    # Totals
    total_cups = sum(d["coffee_count"] for d in filtered)
    total_caffeine = sum(d["total_caffeine_mg"] for d in filtered)
    total_gym = sum(d["gym_minutes"] for d in filtered)
    total_gym_sessions = sum(d["gym_count"] for d in filtered)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("☕ Cups", total_cups)
    c2.metric("💊 Caffeine (mg)", total_caffeine)
    c3.metric("🏋️ Gym (min)", total_gym)
    c4.metric("🏃 Gym Sessions", total_gym_sessions)

    # Daily chart
    if filtered:
        dates = [d["date"] for d in filtered]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=dates, y=[d["coffee_count"] for d in filtered], name="Cups", yaxis="y"))
        fig.add_trace(go.Bar(x=dates, y=[d["gym_minutes"] for d in filtered], name="Gym (min)", yaxis="y2"))
        fig.update_layout(
            title=f"Daily Activity — Last {days} Days",
            xaxis_title="Date",
            yaxis=dict(title="Cups", side="left"),
            yaxis2=dict(title="Gym (min)", overlaying="y", side="right"),
            barmode="group",
            height=400,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data yet. Add some coffee or gym entries!")

    # Correlation
    st.subheader("Correlation")
    if correlation_data["days_used"] < 7:
        st.info("Not enough data yet (need at least 7 days with both coffee and gym entries).")
    elif correlation_data["pearson_r"] is None:
        st.info("Cannot compute correlation — one of the series is constant.")
    else:
        r = correlation_data["pearson_r"]
        strength = "strong" if abs(r) > 0.7 else "moderate" if abs(r) > 0.4 else "weak"
        direction = "positive" if r > 0 else "negative"
        st.metric("Caffeine ↔ Gym Correlation", f"{r:.4f}")
        st.caption(f"A {strength} {direction} correlation between daily caffeine intake and gym minutes ({correlation_data['days_used']} days).")


# ── Coffee ─────────────────────────────────────────────────────────────────

with coffee_tab:
    st.subheader("Add Coffee")
    with st.form("coffee_form", clear_on_submit=True):
        drink_type = st.text_input("Drink type", value="Espresso")
        size_ml = st.number_input("Size (ml)", min_value=1, value=250, step=50)
        caffeine_mg = st.number_input("Caffeine (mg)", min_value=0, value=80, step=10)
        notes = st.text_input("Notes (optional)")
        submitted = st.form_submit_button("Add ☕")
        if submitted:
            try:
                api.create_coffee(
                    drink_type=drink_type,
                    size_ml=size_ml,
                    caffeine_mg=caffeine_mg if caffeine_mg > 0 else None,
                    notes=notes or None,
                    logged_at=_now_local_iso(),
                )
                st.success("Coffee logged!")
                st.rerun()
            except RequestException as exc:
                st.error(f"Failed to add coffee: {exc}")

    st.subheader("Recent Coffees")
    try:
        coffees = api.list_coffees(limit=20)
    except RequestException as exc:
        st.error(f"Could not load coffees: {exc}")
        coffees = []

    for c in coffees:
        col_info, col_del = st.columns([5, 1])
        with col_info:
            caff = f" — {c['caffeine_mg']} mg" if c.get("caffeine_mg") else ""
            st.text(f"{_local_time_str(c['logged_at'])}  |  {c['drink_type']}  |  {c['size_ml']} ml{caff}")
        with col_del:
            if st.button("🗑️", key=f"del_coffee_{c['id']}"):
                try:
                    api.delete_coffee(c["id"])
                    st.rerun()
                except RequestException as exc:
                    st.error(f"Delete failed: {exc}")


# ── Gym ────────────────────────────────────────────────────────────────────

with gym_tab:
    st.subheader("Add Gym Session")
    with st.form("gym_form", clear_on_submit=True):
        activity_type = st.text_input("Activity", value="Weights")
        duration_minutes = st.number_input("Duration (min)", min_value=1, value=60, step=5)
        intensity = st.selectbox("Intensity", ["low", "medium", "high", None], index=1)
        gym_notes = st.text_input("Notes (optional)")
        gym_submitted = st.form_submit_button("Add 🏋️")
        if gym_submitted:
            try:
                api.create_gym_session(
                    activity_type=activity_type,
                    duration_minutes=duration_minutes,
                    intensity=intensity,
                    notes=gym_notes or None,
                    logged_at=_now_local_iso(),
                )
                st.success("Gym session logged!")
                st.rerun()
            except RequestException as exc:
                st.error(f"Failed to add gym session: {exc}")

    st.subheader("Recent Gym Sessions")
    try:
        sessions = api.list_gym_sessions(limit=20)
    except RequestException as exc:
        st.error(f"Could not load gym sessions: {exc}")
        sessions = []

    for s in sessions:
        col_info, col_del = st.columns([5, 1])
        with col_info:
            intens = f" — {s['intensity']}" if s.get("intensity") else ""
            st.text(f"{_local_time_str(s['logged_at'])}  |  {s['activity_type']}  |  {s['duration_minutes']} min{intens}")
        with col_del:
            if st.button("🗑️", key=f"del_gym_{s['id']}"):
                try:
                    api.delete_gym_session(s["id"])
                    st.rerun()
                except RequestException as exc:
                    st.error(f"Delete failed: {exc}")
