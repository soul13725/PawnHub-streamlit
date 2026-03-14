from __future__ import annotations

import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import Puzzle


DEFAULT_PUZZLES = [
    {
        "fen": "6k1/5ppp/8/8/8/5Q2/6PP/6K1 w - - 0 1",
        "solution_uci": "f3a8",
        "puzzle_type": "mate in 1",
        "rating": 600,
    },
    {
        "fen": "r3k2r/ppp2ppp/2n5/3q4/3P4/2P2N2/PP3PPP/R2Q1RK1 w kq - 0 1",
        "solution_uci": "d1e2",
        "puzzle_type": "defensive move",
        "rating": 1000,
    },
    {
        "fen": "2r2rk1/1b3ppp/p3pn2/1p6/3P4/1BN1PN2/PP3PPP/2RR2K1 w - - 0 1",
        "solution_uci": "c3b5",
        "puzzle_type": "tactical combination",
        "rating": 1400,
    },
]


def seed_puzzles_if_empty(db: Session) -> None:
    count = db.execute(select(func.count(Puzzle.id))).scalar_one()
    if count > 0:
        return
    for item in DEFAULT_PUZZLES:
        db.add(Puzzle(**item))


def get_random_puzzle(db: Session) -> Puzzle:
    seed_puzzles_if_empty(db)
    puzzles = db.execute(select(Puzzle)).scalars().all()
    return random.choice(puzzles)


def check_solution(puzzle: Puzzle, attempted_uci: str) -> bool:
    return attempted_uci.strip().lower() == puzzle.solution_uci.strip().lower()


def update_puzzle_stats(stats: dict, correct: bool) -> dict:
    played = stats.get("played", 0) + 1
    solved = stats.get("solved", 0) + (1 if correct else 0)
    streak = (stats.get("streak", 0) + 1) if correct else 0
    accuracy = (solved / played) * 100
    rating = stats.get("rating", 800) + (12 if correct else -10)
    return {
        "played": played,
        "solved": solved,
        "streak": streak,
        "accuracy": round(accuracy, 2),
        "rating": max(100, rating),
    }
