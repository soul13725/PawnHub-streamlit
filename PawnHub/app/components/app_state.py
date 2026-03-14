import chess
import streamlit as st


def init_app_state() -> None:
    defaults = {
        "auth_user": None,
        "auth_token": None,
        "local_game_fen": chess.STARTING_FEN,
        "local_game_moves": [],
        "local_game_mode": "Untimed",
        "bot_game_fen": chess.STARTING_FEN,
        "bot_game_moves": [],
        "bot_difficulty": "Intermediate",
        "training_game_fen": chess.STARTING_FEN,
        "training_messages": [],
        "puzzle_stats": {"played": 0, "solved": 0, "streak": 0, "accuracy": 0.0, "rating": 800},
        "board_flipped": False,
        "time_control": {
            "white": None,
            "black": None,
            "active": "white",
            "last_tick": None,
            "mode": "Untimed",
        },
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def current_user_id() -> int | None:
    user = st.session_state.get("auth_user")
    return user["id"] if user else None
