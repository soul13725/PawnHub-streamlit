from __future__ import annotations

import os

import chess
import chess.engine

from backend.chess_engine.bot import BotEngine
from backend.config import settings


PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def is_hanging_piece(board: chess.Board, square: chess.Square) -> bool:
    piece = board.piece_at(square)
    if not piece or piece.piece_type == chess.KING:
        return False
    attackers = board.attackers(not piece.color, square)
    defenders = board.attackers(piece.color, square)
    return len(attackers) > 0 and len(defenders) == 0


def has_mate_in_one(board: chess.Board) -> bool:
    for move in board.legal_moves:
        board.push(move)
        is_mate = board.is_checkmate()
        board.pop()
        if is_mate:
            return True
    return False


def classify_centipawn_loss(loss_cp: int) -> str:
    if loss_cp >= 300:
        return "blunder"
    if loss_cp >= 140:
        return "mistake"
    if loss_cp >= 70:
        return "inaccuracy"
    return "good"


def detect_simple_fork(board_after: chess.Board, moved_square: chess.Square, mover_color: chess.Color) -> bool:
    piece = board_after.piece_at(moved_square)
    if piece is None:
        return False
    attacked = board_after.attacks(moved_square)
    valuable_targets = 0
    for sq in attacked:
        target = board_after.piece_at(sq)
        if target and target.color != mover_color and PIECE_VALUES[target.piece_type] >= 3:
            valuable_targets += 1
    return valuable_targets >= 2


def _fallback_eval_cp(board: chess.Board) -> int:
    score = 0
    for piece_type, value in PIECE_VALUES.items():
        score += len(board.pieces(piece_type, chess.WHITE)) * value
        score -= len(board.pieces(piece_type, chess.BLACK)) * value
    return score * 100


def _evaluate_with_stockfish(board: chess.Board, depth: int = 14) -> tuple[int, str | None]:
    if not settings.stockfish_path or not os.path.exists(settings.stockfish_path):
        return _fallback_eval_cp(board), None

    try:
        with chess.engine.SimpleEngine.popen_uci(settings.stockfish_path) as engine:
            info = engine.analyse(board, chess.engine.Limit(depth=depth))
            best = engine.play(board, chess.engine.Limit(depth=depth)).move
            score = info["score"].white().score(mate_score=10000)
            return int(score or 0), (best.uci() if best else None)
    except Exception:
        return _fallback_eval_cp(board), None


class TrainingCoach:
    def __init__(self):
        self.bot = BotEngine()

    def analyze_move(self, board_before: chess.Board, move: chess.Move) -> list[str]:
        messages: list[str] = []

        if move not in board_before.legal_moves:
            return ["Illegal move selected."]

        side_to_move = board_before.turn
        before_cp, best_move = _evaluate_with_stockfish(board_before)

        if has_mate_in_one(board_before):
            board_copy = board_before.copy()
            board_copy.push(move)
            if not board_copy.is_checkmate():
                messages.append("You missed a checkmate opportunity.")

        board_after = board_before.copy()
        board_after.push(move)
        after_cp, _ = _evaluate_with_stockfish(board_after)

        before_for_player = before_cp if side_to_move == chess.WHITE else -before_cp
        after_for_player = after_cp if side_to_move == chess.WHITE else -after_cp
        loss_cp = max(0, before_for_player - after_for_player)
        quality = classify_centipawn_loss(loss_cp)

        if quality == "blunder":
            messages.append(f"Blunder: this move drops about {loss_cp} centipawns.")
        elif quality == "mistake":
            messages.append(f"Mistake: this move loses roughly {loss_cp} centipawns.")
        elif quality == "inaccuracy":
            messages.append(f"Inaccuracy: this is about {loss_cp} centipawns worse than best play.")

        if best_move and move.uci() != best_move:
            messages.append(f"Stronger option was {best_move}.")

        moved_piece = board_after.piece_at(move.to_square)
        if moved_piece and PIECE_VALUES[moved_piece.piece_type] >= 3:
            if is_hanging_piece(board_after, move.to_square):
                messages.append("You left a piece undefended.")

        if detect_simple_fork(board_after, move.to_square, side_to_move):
            messages.append("Nice tactic: this move creates a fork threat.")

        if board_after.is_check():
            messages.append("Good tactical idea: your move gives check.")

        if not messages:
            messages.append("Solid move. Keep developing pieces and protect your king.")
        return messages

    def suggest_move(self, board: chess.Board, difficulty: str = "Advanced") -> str:
        move = self.bot.choose_move(board, difficulty)
        return move.uci()
