import chess

from backend.chess_engine.core import ChessEngine


def test_move_legality():
    engine = ChessEngine()
    assert engine.is_legal("e2e4")
    assert not engine.is_legal("e2e5")


def test_checkmate_detection():
    engine = ChessEngine()
    engine.push_move("f2f3")
    engine.push_move("e7e5")
    engine.push_move("g2g4")
    engine.push_move("d8h4")
    status = engine.game_status()
    assert status["is_checkmate"] is True
    assert status["result"] == "0-1"
