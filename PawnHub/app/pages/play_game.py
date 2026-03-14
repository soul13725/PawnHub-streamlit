from __future__ import annotations

import chess
import requests
import streamlit as st

from app.components import chessboard, timers
from app.components.dnd_board import render_dnd_board
from backend.matchmaking.queue import MatchmakingService
from backend.services.game_service import apply_move, create_game


mm_service = MatchmakingService()


def _persist_local_game(db, mode_label: str, moves: list[str], user_id: int | None) -> None:
    if not moves:
        st.warning("No moves to save.")
        return
    game = create_game(db, mode=mode_label, white_id=user_id, black_id=None)
    for uci in moves:
        apply_move(db, game, uci)
    st.success(f"Saved game #{game.id}")


def _render_local_gameplay(db, user_id: int | None) -> None:
    st.subheader("Player vs Player")
    mode = st.selectbox("Time control", list(timers.TIME_CONTROLS.keys()), key="local_mode_select")
    if st.button("Start new local game", key="new_local_game"):
        st.session_state.local_game_fen = chess.STARTING_FEN
        st.session_state.local_game_moves = []
        st.session_state.local_game_mode = mode
        timers.init_clock(mode)
        st.rerun()

    board = chess.Board(st.session_state.local_game_fen)
    last = board.move_stack[-1] if board.move_stack else None

    c1, c2 = st.columns([2, 1])
    with c1:
        orientation = "black" if st.session_state.board_flipped else "white"
        dnd_move_uci = render_dnd_board(
            fen=board.fen(),
            orientation=orientation,
            key="local_dnd_board",
            last_move=last.uci() if last else "",
        )
        if dnd_move_uci:
            move = chess.Move.from_uci(dnd_move_uci)
            if move in board.legal_moves:
                board.push(move)
                st.session_state.local_game_fen = board.fen()
                st.session_state.local_game_moves.append(dnd_move_uci)
                timers.swap_active_player()
                st.rerun()

        with st.expander("Fallback move controls", expanded=False):
            chessboard.render_board(board, "local", flipped=st.session_state.board_flipped, last_move=last)
            fallback_move = chessboard.move_input(board, "local_fallback")
            if fallback_move:
                move = chess.Move.from_uci(fallback_move)
                if move in board.legal_moves:
                    board.push(move)
                    st.session_state.local_game_fen = board.fen()
                    st.session_state.local_game_moves.append(fallback_move)
                    timers.swap_active_player()
                    st.rerun()
    with c2:
        timers.tick_clock()
        timers.render_clocks()

        if st.button("Flip board", key="flip_local"):
            st.session_state.board_flipped = not st.session_state.board_flipped
            st.rerun()

        if st.button("Save game", key="save_local_game"):
            _persist_local_game(db, st.session_state.local_game_mode, st.session_state.local_game_moves, user_id)

    chessboard.render_move_history(board, key="local_move_history_box")

    flagged = timers.time_flagged()
    if flagged:
        winner = "Black" if flagged == "white" else "White"
        st.warning(f"{flagged.title()} flagged on time. {winner} wins.")

    if board.is_game_over(claim_draw=True):
        st.success(f"Game over: {board.result(claim_draw=True)}")


def _render_multiplayer(user_id: int | None) -> None:
    st.subheader("Multiplayer")
    if not user_id:
        st.info("Login to use matchmaking and private games.")
        return

    mode = st.selectbox("Queue mode", ["Bullet", "Blitz", "Rapid", "Untimed"], key="queue_mode")
    if st.button("Join matchmaking queue"):
        mm_service.enqueue(user_id=user_id, mode=mode)
        st.success("Added to queue.")

    if st.button("Find match now"):
        match = mm_service.find_match(user_id=user_id, mode=mode)
        if match:
            st.success(f"Match found: {match[0]} vs {match[1]}")
        else:
            st.info("No opponent available yet.")

    st.markdown("#### Private game")
    if st.button("Create invite code"):
        code = mm_service.create_private_game_code(owner_user_id=user_id)
        st.code(code)

    join_code = st.text_input("Enter invite code", key="join_code")
    if st.button("Join private game"):
        match = mm_service.join_private_game(join_code.strip().upper(), user_id=user_id)
        if match:
            st.success(f"Private game paired: {match[0]} vs {match[1]}")
        else:
            st.error("Invalid or expired code.")

    st.markdown("#### Spectator mode")
    game_key = st.text_input("Game key", key="spectate_key")
    if st.button("Watch"):
        game_data = mm_service.get_active_game(game_key)
        if not game_data:
            st.warning("No active game found.")
        else:
            board = chess.Board(game_data["fen"])
            chessboard.render_board(board, key_prefix="spectator", flipped=False, last_move=None)
            st.write("Moves:", game_data.get("moves", []))

    st.markdown("---")
    st.markdown("### Realtime Multiplayer Bridge (FastAPI WebSocket + Streamlit Polling)")
    api_base = st.text_input("Realtime API base URL", value="http://localhost:8000", key="rt_api_base")

    default_player_id = user_id if user_id else 999001
    rt_player_id = st.number_input("Your realtime player id", min_value=1, value=int(default_player_id), step=1)

    if "rt_game_id" not in st.session_state:
        st.session_state.rt_game_id = ""
    if "rt_version" not in st.session_state:
        st.session_state.rt_version = 0

    mode = st.selectbox("Realtime mode", ["bullet", "blitz", "rapid", "untimed"], key="rt_mode")
    create_col, join_col = st.columns(2)
    with create_col:
        if st.button("Create realtime game", use_container_width=True):
            try:
                response = requests.post(
                    f"{api_base.rstrip('/')}/multiplayer/create",
                    json={"user_id": int(rt_player_id), "mode": mode},
                    timeout=5,
                )
                response.raise_for_status()
                payload = response.json()
                st.session_state.rt_game_id = payload["game_id"]
                st.session_state.rt_version = payload.get("version", 0)
                st.success(f"Created game {payload['game_id']}")
                st.rerun()
            except Exception as exc:
                st.error(f"Create failed: {exc}")

    with join_col:
        join_id = st.text_input("Game ID", key="rt_join_id")
        if st.button("Join realtime game", use_container_width=True):
            try:
                response = requests.post(
                    f"{api_base.rstrip('/')}/multiplayer/{join_id}/join",
                    json={"user_id": int(rt_player_id)},
                    timeout=5,
                )
                response.raise_for_status()
                payload = response.json()
                st.session_state.rt_game_id = payload["game_id"]
                st.session_state.rt_version = payload.get("version", 0)
                st.success(f"Joined game {payload['game_id']}")
                st.rerun()
            except Exception as exc:
                st.error(f"Join failed: {exc}")

    game_id = st.session_state.rt_game_id
    if game_id:
        st.info(f"Active realtime game: {game_id}")
        poll_col, refresh_col = st.columns(2)
        with poll_col:
            if st.button("Poll updates", use_container_width=True):
                try:
                    response = requests.get(
                        f"{api_base.rstrip('/')}/multiplayer/{game_id}/poll",
                        params={"since": int(st.session_state.rt_version)},
                        timeout=5,
                    )
                    response.raise_for_status()
                    payload = response.json()
                    st.session_state.rt_version = payload.get("version", st.session_state.rt_version)
                    st.success(f"Fetched {len(payload.get('events', []))} event(s)")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Poll failed: {exc}")

        with refresh_col:
            if st.button("Refresh state", use_container_width=True):
                st.rerun()

        try:
            response = requests.get(f"{api_base.rstrip('/')}/multiplayer/{game_id}/state", timeout=5)
            response.raise_for_status()
            state = response.json()
            rt_board = chess.Board(state["fen"])

            st.write(
                f"Turn: {state['turn']} | Status: {state['status']} | Players: {state['white_id']} vs {state.get('black_id')}"
            )

            rt_move = render_dnd_board(
                fen=state["fen"],
                orientation="white",
                key="rt_dnd_board",
                last_move=state["moves"][-1] if state["moves"] else "",
            )

            if rt_move:
                try:
                    move_resp = requests.post(
                        f"{api_base.rstrip('/')}/multiplayer/{game_id}/move",
                        json={"user_id": int(rt_player_id), "uci_move": rt_move},
                        timeout=5,
                    )
                    move_resp.raise_for_status()
                    payload = move_resp.json()
                    st.session_state.rt_version = payload.get("version", st.session_state.rt_version)
                    st.success(f"Move submitted: {rt_move}")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Move rejected: {exc}")

            st.text_area("Realtime moves (UCI)", "\n".join(state["moves"]), height=220, key="rt_moves_box")
            if state.get("result"):
                st.success(f"Realtime game finished: {state['result']}")
        except Exception as exc:
            st.error(f"Could not fetch realtime state: {exc}")


def render(db, user_id: int | None) -> None:
    st.title("Play Game")
    tab_local, tab_multi = st.tabs(["Local PvP", "Multiplayer"])
    with tab_local:
        _render_local_gameplay(db, user_id)
    with tab_multi:
        _render_multiplayer(user_id)
