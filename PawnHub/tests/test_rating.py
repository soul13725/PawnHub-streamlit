from backend.rating_system.elo import update_elo


def test_rating_update_white_win():
    result = update_elo(1200, 1200, score_a=1.0, k_factor=24)
    assert result.new_a > 1200
    assert result.new_b < 1200


def test_rating_update_draw():
    result = update_elo(1400, 1200, score_a=0.5, k_factor=24)
    assert result.new_a < 1400
    assert result.new_b > 1200
