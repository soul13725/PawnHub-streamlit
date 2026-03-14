from __future__ import annotations

import chess
import streamlit as st

from app.components import chessboard
from app.components.dnd_board import render_dnd_board
from backend.chess_engine.bot import BotEngine, DIFFICULTIES


bot_engine = BotEngine()


def render() -> None:
    st.title("Play Bot")

    difficulty = st.selectbox("Bot level", list(DIFFICULTIES.keys()), key="bot_level")
    st.caption(f"Approximate ELO: {DIFFICULTIES[difficulty].elo}")

    if st.button("Start new bot game"):
        st.session_state.bot_game_fen = chess.STARTING_FEN
        st.session_state.bot_game_moves = []
        st.session_state.bot_difficulty = difficulty
        st.rerun()

    board = chess.Board(st.session_state.bot_game_fen)
    last = board.move_stack[-1] if board.move_stack else None

    c1, c2 = st.columns([2, 1])
    with c1:
        orientation = "black" if st.session_state.board_flipped else "white"
        dnd_move = render_dnd_board(
            fen=board.fen(),
            orientation=orientation,
            key="bot_dnd_board",
            last_move=last.uci() if last else "",
        )
        if dnd_move:
            player_move = chess.Move.from_uci(dnd_move)
            if player_move in board.legal_moves:
                board.push(player_move)
                st.session_state.bot_game_moves.append(dnd_move)

                if not board.is_game_over(claim_draw=True):
                    bot_move = bot_engine.choose_move(board, st.session_state.bot_difficulty)
                    board.push(bot_move)
                    st.session_state.bot_game_moves.append(bot_move.uci())
                    st.info(f"Bot played: {bot_move.uci()}")

                st.session_state.bot_game_fen = board.fen()
                st.rerun()

        with st.expander("Fallback move controls", expanded=False):
            chessboard.render_board(board, "bot", flipped=st.session_state.board_flipped, last_move=last)
            player_move_uci = chessboard.move_input(board, "bot_player")
            if player_move_uci:
                player_move = chess.Move.from_uci(player_move_uci)
                if player_move in board.legal_moves:
                    board.push(player_move)
                    st.session_state.bot_game_moves.append(player_move_uci)

                    if not board.is_game_over(claim_draw=True):
                        bot_move = bot_engine.choose_move(board, st.session_state.bot_difficulty)
                        board.push(bot_move)
                        st.session_state.bot_game_moves.append(bot_move.uci())
                        st.info(f"Bot played: {bot_move.uci()}")

                    st.session_state.bot_game_fen = board.fen()
                    st.rerun()
    with c2:
        st.write("You are White. Bot is Black.")
        st.caption("Drag pieces on the board to play moves with animation.")

        if st.button("Run Bot vs Bot (20 plies)"):
            temp = board.copy()
            for _ in range(20):
                if temp.is_game_over(claim_draw=True):
                    break
                mv = bot_engine.choose_move(temp, st.session_state.bot_difficulty)
                temp.push(mv)
            st.session_state.bot_game_fen = temp.fen()
            st.rerun()

    chessboard.render_move_history(board, key="bot_move_history_box")
    if board.is_game_over(claim_draw=True):
        st.success(f"Game finished: {board.result(claim_draw=True)}")
