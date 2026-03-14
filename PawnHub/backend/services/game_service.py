from __future__ import annotations

from datetime import datetime

import chess
import chess.pgn
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Game, Move, RatingHistory, User
from backend.rating_system.elo import update_elo


def create_game(db: Session, mode: str, white_id: int | None = None, black_id: int | None = None) -> Game:
    game = Game(mode=mode, white_id=white_id, black_id=black_id, current_fen=chess.STARTING_FEN)
    db.add(game)
    db.flush()
    return game


def _build_pgn_from_uci(moves_uci: list[str]) -> str:
    board = chess.Board()
    game = chess.pgn.Game()
    node = game
    for uci in moves_uci:
        move = chess.Move.from_uci(uci)
        node = node.add_variation(move)
        board.push(move)
    if board.is_game_over(claim_draw=True):
        game.headers["Result"] = board.result(claim_draw=True)
    return str(game)


def apply_move(db: Session, game: Game, uci_move: str) -> Move:
    board = chess.Board(game.current_fen)
    move = chess.Move.from_uci(uci_move)
    if move not in board.legal_moves:
        raise ValueError("Illegal move")

    san = board.san(move)
    board.push(move)
    game.current_fen = board.fen()

    move_row = Move(
        game_id=game.id,
        ply=len(board.move_stack),
        san=san,
        uci=uci_move,
        fen_after=game.current_fen,
    )
    db.add(move_row)
    db.flush()

    all_moves = db.execute(select(Move).where(Move.game_id == game.id).order_by(Move.ply)).scalars().all()
    game.pgn = _build_pgn_from_uci([m.uci for m in all_moves])

    if board.is_game_over(claim_draw=True):
        game.is_finished = True
        game.result = board.result(claim_draw=True)
        game.ended_at = datetime.utcnow()
        _apply_player_results(db, game)

    return move_row


def _apply_player_results(db: Session, game: Game) -> None:
    if not game.white_id or not game.black_id:
        return

    white = db.get(User, game.white_id)
    black = db.get(User, game.black_id)
    if not white or not black:
        return

    white.games_played += 1
    black.games_played += 1

    if game.result == "1-0":
        white.wins += 1
        black.losses += 1
        score_white = 1.0
        game.winner_id = white.id
    elif game.result == "0-1":
        black.wins += 1
        white.losses += 1
        score_white = 0.0
        game.winner_id = black.id
    else:
        white.draws += 1
        black.draws += 1
        score_white = 0.5

    new = update_elo(white.rating, black.rating, score_white)
    white.rating = new.new_a
    black.rating = new.new_b
    db.add(RatingHistory(user_id=white.id, rating=white.rating, delta=new.delta_a, reason="game"))
    db.add(RatingHistory(user_id=black.id, rating=black.rating, delta=new.delta_b, reason="game"))
