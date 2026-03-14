from __future__ import annotations

import chess
import chess.svg
import streamlit as st


def _san_history(board: chess.Board) -> list[str]:
    temp = chess.Board()
    sans: list[str] = []
    for move in board.move_stack:
        sans.append(temp.san(move))
        temp.push(move)
    return sans


def render_board(board: chess.Board, key_prefix: str, flipped: bool = False, last_move: chess.Move | None = None) -> None:
    svg = chess.svg.board(
        board=board,
        size=520,
        flipped=flipped,
        lastmove=last_move,
        check=board.king(board.turn) if board.is_check() else None,
    )
    st.components.v1.html(svg, height=540)


def move_input(board: chess.Board, key_prefix: str) -> str | None:
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None

    from_options = sorted({chess.square_name(move.from_square) for move in legal_moves})
    from_sq = st.selectbox("From", from_options, key=f"{key_prefix}_from")
    to_options = sorted(
        {
            chess.square_name(move.to_square)
            for move in legal_moves
            if chess.square_name(move.from_square) == from_sq
        }
    )
    to_sq = st.selectbox("To", to_options, key=f"{key_prefix}_to")

    promotion_piece = st.selectbox(
        "Promotion",
        ["q", "r", "b", "n"],
        index=0,
        key=f"{key_prefix}_promo",
        help="Used only when a pawn promotes.",
    )

    legal_targets = [
        move
        for move in legal_moves
        if chess.square_name(move.from_square) == from_sq and chess.square_name(move.to_square) == to_sq
    ]
    if not legal_targets:
        st.warning("No legal move for selected squares.")
        return None

    if st.button("Play move", key=f"{key_prefix}_play", use_container_width=True):
        if len(legal_targets) == 1:
            return legal_targets[0].uci()
        # Promotion branch where same from/to can map to multiple moves.
        return f"{from_sq}{to_sq}{promotion_piece}"
    return None


def render_move_history(board: chess.Board, key: str = "move_history_box") -> None:
    sans = _san_history(board)
    rows = []
    for idx in range(0, len(sans), 2):
        move_no = (idx // 2) + 1
        white = sans[idx]
        black = sans[idx + 1] if idx + 1 < len(sans) else ""
        rows.append(f"{move_no}. {white} {black}")
    st.text_area("Move history", value="\n".join(rows), height=220, key=key)
