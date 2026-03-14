import streamlit as st

from app.dashboards.profile_dashboard import render_profile_dashboard


def render(db, user) -> None:
    st.title("Profile Dashboard")
    if not user:
        st.info("Login to view your full profile dashboard.")
        return
    render_profile_dashboard(db, user)
