from __future__ import annotations

import io
import os

import chess
import chess.engine
import chess.pgn

from backend.chess_engine.bot import evaluate_material
from backend.config import settings


def evaluate_position(board: chess.Board) -> dict:
    stockfish_path = settings.stockfish_path
    if stockfish_path and os.path.exists(stockfish_path):
        try:
            with chess.engine.SimpleEngine.popen_uci(stockfish_path) as engine:
                info = engine.analyse(board, chess.engine.Limit(depth=12))
                best = engine.play(board, chess.engine.Limit(depth=12)).move
                score = info["score"].white().score(mate_score=10000)
                return {"score_cp": score or 0, "best_move": best.uci() if best else None, "source": "stockfish"}
        except Exception:
            pass

    mat = evaluate_material(board)
    cp = mat * 100
    return {"score_cp": cp, "best_move": None, "source": "material-fallback"}


def analyze_pgn(pgn_text: str) -> list[dict]:
    handle = io.StringIO(pgn_text)
    game = chess.pgn.read_game(handle)
    if game is None:
        return []

    board = game.board()
    results = []
    ply = 0
    for move in game.mainline_moves():
        ply += 1
        san = board.san(move)
        board.push(move)
        eval_data = evaluate_position(board)
        results.append(
            {
                "ply": ply,
                "san": san,
                "uci": move.uci(),
                "score_cp": eval_data["score_cp"],
                "best_move": eval_data["best_move"],
                "fen": board.fen(),
            }
        )
    return results
