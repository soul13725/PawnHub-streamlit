import chess
import streamlit as st

from app.components.chessboard import render_board
from backend.models import Puzzle
from backend.services.puzzle_service import check_solution, get_random_puzzle, update_puzzle_stats


def render(db) -> None:
    st.title("Puzzles")

    if "active_puzzle_id" not in st.session_state:
        puzzle = get_random_puzzle(db)
        st.session_state.active_puzzle_id = puzzle.id

    puzzle = db.get(Puzzle, st.session_state.active_puzzle_id)
    if puzzle is None:
        puzzle = get_random_puzzle(db)
        st.session_state.active_puzzle_id = puzzle.id

    board = chess.Board(puzzle.fen)
    render_board(board, key_prefix="puzzle", flipped=False, last_move=None)

    st.write(f"Type: {puzzle.puzzle_type} | Rating: {puzzle.rating}")
    attempt = st.text_input("Your move (UCI)", key="puzzle_attempt")

    if st.button("Submit puzzle move"):
        correct = check_solution(puzzle, attempt)
        st.session_state.puzzle_stats = update_puzzle_stats(st.session_state.puzzle_stats, correct)
        if correct:
            st.success("Correct!")
            next_puzzle = get_random_puzzle(db)
            st.session_state.active_puzzle_id = next_puzzle.id
            st.rerun()
        else:
            st.error("Not quite. Try again.")

    stats = st.session_state.puzzle_stats
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Puzzle Rating", stats["rating"])
    c2.metric("Streak", stats["streak"])
    c3.metric("Solved", f"{stats['solved']}/{stats['played']}")
    c4.metric("Accuracy", f"{stats['accuracy']}%")
