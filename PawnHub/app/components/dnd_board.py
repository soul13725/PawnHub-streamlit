from __future__ import annotations

from pathlib import Path

import streamlit.components.v1 as components


_COMPONENT_DIR = Path(__file__).resolve().parent / "frontend" / "dnd_board"
_dnd_component = components.declare_component("pawnhub_dnd_board", path=str(_COMPONENT_DIR))


def render_dnd_board(fen: str, orientation: str, key: str, last_move: str = "") -> str | None:
    payload = _dnd_component(
        fen=fen,
        orientation=orientation,
        last_move=last_move,
        key=key,
        default=None,
    )
    if not payload:
        return None
    move = payload.get("move") if isinstance(payload, dict) else None
    return move
