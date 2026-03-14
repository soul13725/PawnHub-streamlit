from __future__ import annotations

import chess
import streamlit as st

from app.components import chessboard
from backend.training_engine.coach import TrainingCoach
from backend.training_engine.modules import TRAINING_MODULES


coach = TrainingCoach()


def render() -> None:
    st.title("Training")

    module_name = st.selectbox("Training module", list(TRAINING_MODULES.keys()))
    module = TRAINING_MODULES[module_name]

    st.markdown("### Topics")
    for topic in module["topics"]:
        st.write(f"- {topic}")

    st.markdown("### Quick Lessons")
    for lesson in module["lessons"]:
        st.info(lesson)

    if st.button("Reset training board"):
        st.session_state.training_game_fen = chess.STARTING_FEN
        st.session_state.training_messages = []
        st.rerun()

    board = chess.Board(st.session_state.training_game_fen)
    chessboard.render_board(board, key_prefix="training", flipped=False, last_move=board.move_stack[-1] if board.move_stack else None)

    move_uci = chessboard.move_input(board, key_prefix="training_move")
    if move_uci:
        move = chess.Move.from_uci(move_uci)
        if move in board.legal_moves:
            before = board.copy()
            messages = coach.analyze_move(before, move)
            board.push(move)
            st.session_state.training_game_fen = board.fen()
            st.session_state.training_messages = messages
            st.rerun()

    if st.button("Suggest better move"):
        suggestion = coach.suggest_move(board)
        st.success(f"Coach suggests: {suggestion}")

    st.markdown("### Coach Feedback")
    for msg in st.session_state.training_messages:
        st.warning(msg)
