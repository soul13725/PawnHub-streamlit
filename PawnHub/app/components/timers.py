from __future__ import annotations

from datetime import datetime

import streamlit as st


TIME_CONTROLS = {
    "Untimed": None,
    "Bullet (1 min)": 60,
    "Blitz (5 min)": 5 * 60,
    "Rapid (10 min)": 10 * 60,
}


def init_clock(mode: str) -> None:
    seconds = TIME_CONTROLS.get(mode)
    st.session_state.time_control = {
        "white": seconds,
        "black": seconds,
        "active": "white",
        "last_tick": datetime.utcnow(),
        "mode": mode,
    }


def _format_seconds(value: int | None) -> str:
    if value is None:
        return "--:--"
    minutes, seconds = divmod(max(0, value), 60)
    return f"{minutes:02d}:{seconds:02d}"


def tick_clock() -> None:
    state = st.session_state.time_control
    if state["mode"] == "Untimed" or state["white"] is None:
        return
    now = datetime.utcnow()
    elapsed = int((now - state["last_tick"]).total_seconds())
    if elapsed <= 0:
        return
    active = state["active"]
    state[active] = max(0, state[active] - elapsed)
    state["last_tick"] = now
    st.session_state.time_control = state


def swap_active_player() -> None:
    state = st.session_state.time_control
    state["active"] = "black" if state["active"] == "white" else "white"
    state["last_tick"] = datetime.utcnow()
    st.session_state.time_control = state


def time_flagged() -> str | None:
    state = st.session_state.time_control
    if state["mode"] == "Untimed" or state["white"] is None:
        return None
    if state["white"] <= 0:
        return "white"
    if state["black"] <= 0:
        return "black"
    return None


def render_clocks() -> None:
    state = st.session_state.time_control
    col_w, col_b = st.columns(2)
    with col_w:
        st.metric("White", _format_seconds(state["white"]))
    with col_b:
        st.metric("Black", _format_seconds(state["black"]))
