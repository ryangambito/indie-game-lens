from datetime import date

from config import DEFAULTS
from filters import find_matches, passes_review_filter, passes_store_filter

TODAY = date(2026, 12, 27)


def make_game(**changes):
    """Return a game that passes every filter, with any changes you ask for."""
    game = {
        "name": "Test Game",
        "reviews": 300,
        "rating": 30,
        "price": 999,
        "early_access": False,
        "released": date(2025, 6, 1),
    }
    return {**game, **changes}


def test_keeps_a_low_rated_game():
    assert passes_review_filter(reviews=100, rating=30, settings=DEFAULTS)


def test_skips_a_game_with_too_few_reviews():
    assert not passes_review_filter(reviews=99, rating=30, settings=DEFAULTS)


def test_skips_a_game_with_too_many_reviews():
    assert passes_review_filter(reviews=600, rating=30, settings=DEFAULTS)
    assert not passes_review_filter(reviews=601, rating=30, settings=DEFAULTS)


def test_skips_a_game_rated_too_high():
    assert passes_review_filter(reviews=300, rating=39, settings=DEFAULTS)
    assert not passes_review_filter(reviews=300, rating=40, settings=DEFAULTS)


def test_keeps_a_paid_recent_finished_game():
    assert passes_store_filter(make_game(), DEFAULTS, TODAY)


def test_skips_free_early_access_and_old_games():
    assert not passes_store_filter(make_game(price=0), DEFAULTS, TODAY)
    assert not passes_store_filter(make_game(early_access=True), DEFAULTS, TODAY)
    assert not passes_store_filter(make_game(released=date(2020, 1, 1)), DEFAULTS, TODAY)


def test_settings_can_allow_free_games():
    settings = {**DEFAULTS, "include_free": True}
    assert passes_store_filter(make_game(price=0), settings, TODAY)


def test_most_reviewed_match_comes_first():
    games = [make_game(reviews=150), make_game(reviews=400), make_game(rating=90)]
    matches = find_matches(games, DEFAULTS, TODAY)
    assert [game["reviews"] for game in matches] == [400, 150]