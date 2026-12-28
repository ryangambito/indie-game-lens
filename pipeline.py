"""Runs every step for one game: reviews, Claude, checking and scoring."""
import hashlib
import json

import steam_client
from analyzer import PROMPT_FILE, analyze, build_reviews_text, check_analysis
from scoring import opportunity_score, repetition_rating


def saved_path(app_id, model):
    """Return the file for this game's finished analysis."""
    # The name depends on the model and prompt.txt, so changing either one
    # gives a new file and a new analysis. Otherwise the saved one is reused.
    question = model + PROMPT_FILE.read_text(encoding="utf-8")
    name = hashlib.sha256(question.encode()).hexdigest()[:12]
    return steam_client.CACHE_DIR / f"analysis-{app_id}-{name}.json"


def count_reviews(themes):
    """Keep each point's summary and how many reviews support it."""
    return [{"summary": theme.summary, "count": len(theme.review_ids)} for theme in themes]


def run_analysis(game, model):
    """Get the reviews, ask Claude, check the answer and calculate the score."""
    negative = steam_client.get_reviews(game["app_id"], steam_client.NEGATIVE)
    positive = steam_client.get_reviews(game["app_id"], steam_client.POSITIVE)
    if len(negative) < 3:
        raise RuntimeError("Steam returned fewer than 3 negative English reviews")

    analysis, tokens = analyze(build_reviews_text(game["name"], negative, positive), model)
    checked = check_analysis(analysis, negative, positive)

    complaints = count_reviews(checked.complaints)
    top_count = complaints[0]["count"] if complaints else 0
    repetition = repetition_rating(top_count, len(negative))
    result = {
        "complaints": complaints,
        "strengths": count_reviews(checked.strengths),
        "score": opportunity_score(checked.fixability, checked.core_appeal, repetition),
        "reason": checked.reason,
    }
    return result, tokens


def analyze_game(game, model):
    """Return the game with its analysis added, and the tokens used."""
    path = saved_path(game["app_id"], model)
    if path.exists():
        print("  Using the saved analysis")
        result, tokens = json.loads(path.read_text(encoding="utf-8")), 0
    else:
        result, tokens = run_analysis(game, model)
        steam_client.write_cache(path, result)
    return {**game, **result}, tokens    # like PHP's array_merge($game, $result)