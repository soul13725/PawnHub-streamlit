import streamlit as st

from app.visualizations.charts import opening_usage_bar, rating_line_chart, win_rate_pie
from backend.services.analytics_service import opening_usage, rating_timeseries, recent_games_for_user, win_rate


def render_profile_dashboard(db, user) -> None:
    st.subheader("Profile Dashboard")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rating", user.rating)
    c2.metric("Games", user.games_played)
    c3.metric("Wins", user.wins)
    c4.metric("Win Rate", f"{win_rate(user)}%")

    ratings = rating_timeseries(db, user.id)
    st.plotly_chart(rating_line_chart(ratings), use_container_width=True)

    st.plotly_chart(win_rate_pie(user.wins, user.losses, user.draws), use_container_width=True)

    recent = recent_games_for_user(db, user.id, limit=20)
    open_df = opening_usage(recent)
    st.plotly_chart(opening_usage_bar(open_df), use_container_width=True)

    st.markdown("### Recent Games")
    for game in recent[:10]:
        st.write(f"Game #{game.id} | {game.mode} | Result: {game.result or '*'}")
