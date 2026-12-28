from datetime import date, timedelta


def passes_review_filter(reviews, rating, settings):
    """True when a game is inside the review and rating ranges."""
    enough_reviews = settings["min_reviews"] <= reviews <= settings["max_reviews"]
    low_rating = settings["min_rating"] <= rating <= settings["max_rating"]
    return enough_reviews and low_rating


def passes_store_filter(game, settings, today):
    """True when the price, release date and Early Access status are allowed."""
    # A free game has the price 0, and a game that isn't for sale has None.
    # Python treats both as false, so "not price" catches the two together.
    if not game["price"] and not settings["include_free"]:
        return False
    if game["early_access"] and not settings["include_early_access"]:
        return False
    if game["released"] is None:
        return False
    oldest_allowed = today - timedelta(days=365 * settings["years"])
    return game["released"] >= oldest_allowed


def find_matches(games, settings, today=None):
    """Return the games that pass both filters, most reviewed first."""
    today = today or date.today()
    matches = [
        game for game in games
        if passes_review_filter(game["reviews"], game["rating"], settings)
        and passes_store_filter(game, settings, today)
    ]
    return sorted(matches, key=lambda game: game["reviews"], reverse=True)