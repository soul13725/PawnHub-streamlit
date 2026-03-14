from __future__ import annotations

from collections import Counter

import chess.pgn
import pandas as pd
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.models import Game, RatingHistory, User


def leaderboard(db: Session, limit: int = 20) -> list[User]:
    return db.execute(select(User).order_by(desc(User.rating)).limit(limit)).scalars().all()


def recent_games_for_user(db: Session, user_id: int, limit: int = 10) -> list[Game]:
    stmt = (
        select(Game)
        .where((Game.white_id == user_id) | (Game.black_id == user_id))
        .order_by(desc(Game.created_at))
        .limit(limit)
    )
    return db.execute(stmt).scalars().all()


def rating_timeseries(db: Session, user_id: int) -> pd.DataFrame:
    rows = db.execute(
        select(RatingHistory).where(RatingHistory.user_id == user_id).order_by(RatingHistory.created_at)
    ).scalars().all()
    if not rows:
        return pd.DataFrame([{"index": 0, "rating": 1200}])
    return pd.DataFrame(
        [{"index": i + 1, "rating": r.rating, "delta": r.delta, "date": r.created_at} for i, r in enumerate(rows)]
    )


def win_rate(user: User) -> float:
    if user.games_played == 0:
        return 0.0
    return round((user.wins / user.games_played) * 100, 2)


def opening_usage(games: list[Game]) -> pd.DataFrame:
    counts = Counter()
    for game in games:
        if not game.pgn:
            continue
        first_token = "Unknown"
        for token in game.pgn.split():
            if token and token[0].isalpha() and "." not in token and "[" not in token:
                first_token = token
                break
        counts[first_token] += 1
    if not counts:
        counts["Unknown"] = 1
    return pd.DataFrame([{"opening": k, "count": v} for k, v in counts.items()])


def mistake_frequency(training_accuracy: float) -> pd.DataFrame:
    mistakes = max(0, round(100 - training_accuracy))
    return pd.DataFrame(
        [
            {"bucket": "Mistakes", "value": mistakes},
            {"bucket": "Clean moves", "value": 100 - mistakes},
        ]
    )
