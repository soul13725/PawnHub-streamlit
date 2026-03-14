import streamlit as st

from app.components.app_state import init_app_state
from app.components.auth_ui import render_auth_panel
from app.pages import analysis, home, leaderboard, play_bot, play_game, profile, puzzles, training
from backend.database.session import SessionLocal, init_db
from backend.models import User


st.set_page_config(page_title="PawnHub", page_icon="♟", layout="wide")

init_db()
init_app_state()


def get_current_user(db):
    auth_user = st.session_state.get("auth_user")
    if not auth_user:
        return None
    return db.get(User, auth_user["id"])


def main() -> None:
    with SessionLocal() as db:
        render_auth_panel(db)

        st.sidebar.markdown("---")
        page = st.sidebar.radio(
            "Navigate",
            [
                "Home",
                "Play Game",
                "Play Bot",
                "Training",
                "Puzzles",
                "Leaderboard",
                "Profile Dashboard",
                "Game Analysis",
            ],
        )

        user = get_current_user(db)

        if page == "Home":
            home.render()
        elif page == "Play Game":
            play_game.render(db, user_id=user.id if user else None)
        elif page == "Play Bot":
            play_bot.render()
        elif page == "Training":
            training.render()
        elif page == "Puzzles":
            puzzles.render(db)
        elif page == "Leaderboard":
            leaderboard.render(db)
        elif page == "Profile Dashboard":
            profile.render(db, user)
        elif page == "Game Analysis":
            analysis.render()

        db.commit()


if __name__ == "__main__":
    main()
