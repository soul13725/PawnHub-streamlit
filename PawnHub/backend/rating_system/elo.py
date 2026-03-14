from dataclasses import dataclass


@dataclass
class EloResult:
    new_a: int
    new_b: int
    delta_a: int
    delta_b: int


def expected_score(player_rating: int, opponent_rating: int) -> float:
    return 1.0 / (1.0 + 10 ** ((opponent_rating - player_rating) / 400))


def update_elo(rating_a: int, rating_b: int, score_a: float, k_factor: int = 24) -> EloResult:
    exp_a = expected_score(rating_a, rating_b)
    exp_b = expected_score(rating_b, rating_a)
    delta_a = round(k_factor * (score_a - exp_a))
    score_b = 1.0 - score_a
    delta_b = round(k_factor * (score_b - exp_b))
    return EloResult(
        new_a=rating_a + delta_a,
        new_b=rating_b + delta_b,
        delta_a=delta_a,
        delta_b=delta_b,
    )
