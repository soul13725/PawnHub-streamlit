from __future__ import annotations

import os
import random
from dataclasses import dataclass

import chess
import chess.engine

from backend.config import settings


PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


@dataclass(frozen=True)
class DifficultyConfig:
    elo: int
    depth: int
    randomness: float


DIFFICULTIES = {
    "Beginner": DifficultyConfig(elo=400, depth=1, randomness=0.45),
    "Intermediate": DifficultyConfig(elo=1000, depth=3, randomness=0.25),
    "Advanced": DifficultyConfig(elo=1600, depth=7, randomness=0.1),
    "Expert": DifficultyConfig(elo=2200, depth=12, randomness=0.02),
}


def evaluate_material(board: chess.Board) -> int:
    score = 0
    for piece_type, value in PIECE_VALUES.items():
        score += len(board.pieces(piece_type, chess.WHITE)) * value
        score -= len(board.pieces(piece_type, chess.BLACK)) * value
    return score


class BotEngine:
    def __init__(self, stockfish_path: str | None = None):
        self.stockfish_path = stockfish_path or settings.stockfish_path

    def choose_move(self, board: chess.Board, difficulty_name: str) -> chess.Move:
        config = DIFFICULTIES[difficulty_name]
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            raise ValueError("No legal moves available")

        if random.random() < config.randomness:
            return random.choice(legal_moves)

        if self.stockfish_path and os.path.exists(self.stockfish_path):
            try:
                with chess.engine.SimpleEngine.popen_uci(self.stockfish_path) as engine:
                    result = engine.play(board, chess.engine.Limit(depth=config.depth))
                    if result.move:
                        return result.move
            except Exception:
                pass

        return self._fallback_heuristic_move(board)

    def _fallback_heuristic_move(self, board: chess.Board) -> chess.Move:
        legal_moves = list(board.legal_moves)

        checking_moves = []
        captures = []
        scored = []
        for move in legal_moves:
            if board.is_capture(move):
                captures.append(move)

            board.push(move)
            if board.is_check():
                checking_moves.append(move)

            score = evaluate_material(board)
            score = score if board.turn == chess.BLACK else -score
            scored.append((score, move))
            board.pop()

        if checking_moves:
            return random.choice(checking_moves)
        if captures:
            return random.choice(captures)

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[0][1]
