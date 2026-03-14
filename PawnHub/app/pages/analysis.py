import pandas as pd
import streamlit as st
import chess

from app.components.chessboard import render_board
from app.visualizations.charts import evaluation_bar, evaluation_chart
from backend.services.analysis_service import analyze_pgn


DEFAULT_PGN = """[Event \"Friendly\"]
[Site \"PawnHub\"]
[Date \"2026.03.14\"]
[Round \"1\"]
[White \"White\"]
[Black \"Black\"]
[Result \"1-0\"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. Qh5 Nf6 5. Qxf7# 1-0
"""


def render() -> None:
    st.title("Game Analysis")

    pgn_text = st.text_area("Paste PGN", value=DEFAULT_PGN, height=220)
    if st.button("Analyze game"):
        rows = analyze_pgn(pgn_text)
        if not rows:
            st.error("Invalid PGN or no moves found.")
            return

        df = pd.DataFrame(rows)
        st.plotly_chart(evaluation_chart(df), use_container_width=True)
        st.plotly_chart(evaluation_bar(int(df.iloc[-1]["score_cp"])), use_container_width=True)

        st.dataframe(df[["ply", "san", "uci", "score_cp", "best_move"]], use_container_width=True)

        ply = st.slider("Replay move", min_value=0, max_value=len(rows), value=len(rows))
        board = chess.Board()
        for i in range(ply):
            board.push(chess.Move.from_uci(rows[i]["uci"]))
        render_board(board, key_prefix="analysis_board", flipped=False, last_move=board.move_stack[-1] if board.move_stack else None)
