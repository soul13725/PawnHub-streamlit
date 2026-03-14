import streamlit as st

from backend.services.analytics_service import leaderboard


def render(db) -> None:
    st.title("Leaderboard")
    top_users = leaderboard(db, limit=50)
    data = [
        {
            "Rank": idx + 1,
            "Username": user.username,
            "Rating": user.rating,
            "Games": user.games_played,
            "W": user.wins,
            "L": user.losses,
            "D": user.draws,
        }
        for idx, user in enumerate(top_users)
    ]
    st.dataframe(data, use_container_width=True)
