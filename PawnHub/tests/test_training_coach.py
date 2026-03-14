import chess

from backend.training_engine.coach import TrainingCoach, classify_centipawn_loss


def test_coach_feedback_has_message():
    coach = TrainingCoach()
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")
    messages = coach.analyze_move(board, move)
    assert len(messages) >= 1


def test_coach_missed_mate_message():
    coach = TrainingCoach()
    board = chess.Board("6k1/5ppp/8/8/8/5Q2/6PP/6K1 w - - 0 1")
    move = chess.Move.from_uci("f3f4")
    messages = coach.analyze_move(board, move)
    assert any("checkmate opportunity" in msg.lower() for msg in messages)


def test_centipawn_loss_classifier():
    assert classify_centipawn_loss(20) == "good"
    assert classify_centipawn_loss(80) == "inaccuracy"
    assert classify_centipawn_loss(180) == "mistake"
    assert classify_centipawn_loss(400) == "blunder"
