"""Gets tags, games and reviews from Steam.

Every answer is saved in cache/, so running the tool again is fast and does
not ask Steam for the same thing twice.
"""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

TAGS_URL = "https://store.steampowered.com/tagdata/populartags/english"
GAMES_URL = "https://api.steampowered.com/IStoreQueryService/Query/v1/"
REVIEWS_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_SECONDS = 24 * 60 * 60
CALL_WAIT = 1                 # seconds to wait after every real call
RETRY_WAITS = [10, 30, 90]    # seconds to wait before each retry after a 429
PAGE_SIZE = 1000              # games per call

POSITIVE = 1                  # Steam's codes for the two kinds of review
NEGATIVE = 2


# ---- Saving answers ----

def cache_path(url, params):
    """Return the file where the answer to this exact question is saved."""
    # sort_keys makes the same params give the same text, whatever their order.
    question = url + json.dumps(params, sort_keys=True)
    # A hash turns that long text into a short name that is safe for a file.
    name = hashlib.sha256(question.encode()).hexdigest()
    return CACHE_DIR / f"{name}.json"


def read_cache(path):
    """Return a saved answer, or None if it is missing, too old or damaged."""
    if not path.exists():
        return None
    age = time.time() - path.stat().st_mtime    # st_mtime = when it was saved
    if age > CACHE_SECONDS:
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:    # not valid JSON, e.g. the tool was stopped mid-save
        return None


def write_cache(path, data):
    """Save an answer as a JSON file."""
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def remove_authors(data):
    """Delete who wrote each review. We only need the text, not the person."""
    # Only review answers have this shape. Others pass through unchanged.
    if isinstance(data, dict) and "response" in data:
        for review in data["response"].get("reviews", []):
            review.pop("author", None)


# ---- Calling Steam ----

def call_once(url, params):
    """Make one real call, then pause so we never call too fast."""
    response = requests.get(url, params=params, timeout=30)
    time.sleep(CALL_WAIT)
    return response


def fetch_json(url, params):
    """Get an answer from Steam, waiting and retrying if it says slow down."""
    response = call_once(url, params)
    for wait in RETRY_WAITS:
        if response.status_code != 429:    # 429 means "too many requests"
            break
        print(f"Too many requests. Waiting {wait} seconds...")
        time.sleep(wait)
        response = call_once(url, params)

    if response.status_code == 429:
        raise RuntimeError(
            f"Steam still says 'too many requests' after "
            f"{len(RETRY_WAITS)} retries. Try again later."
        )
    response.raise_for_status()    # stop here on any other error
    return response.json()


def get_json(url, params):
    """Return the answer for a web address, from cache/ when we have it."""
    path = cache_path(url, params)
    saved = read_cache(path)
    if saved is not None:
        return saved

    data = fetch_json(url, params)    # an error stops here, so it is not saved
    remove_authors(data)              # must happen before saving
    if data not in ({}, {"response": {}}):    # don't keep an empty answer for 24 hours
        write_cache(path, data)
    return data


# ---- Tags and games ----

def get_tags():
    """Return Steam's tags as {tag_id: name}, such as {4328: "City Builder"}."""
    return {tag["tagid"]: tag["name"] for tag in get_json(TAGS_URL, {})}


def to_game(item, tag_names):
    """Pick the parts we need from Steam's long description of one game."""
    reviews = item.get("reviews", {}).get("summary_filtered", {})
    released = item.get("release", {}).get("steam_release_date")
    # Free games, and games no longer for sale, have no purchase option.
    offer = item.get("best_purchase_option", {})
    price = 0 if item.get("is_free") else offer.get("final_price_in_cents")

    return {
        "app_id": item["appid"],
        "name": item.get("name", ""),
        "description": item.get("basic_info", {}).get("short_description", ""),
        "tags": [tag_names[i] for i in item.get("tagids", []) if i in tag_names],
        "price": None if price is None else int(price),    # in US cents
        "reviews": reviews.get("review_count", 0),
        "rating": reviews.get("percent_positive", 0),
        "early_access": item.get("is_early_access", False),
        # Steam gives the date as seconds since 1970, like PHP's time().
        "released": datetime.fromtimestamp(released, timezone.utc).date() if released else None,
    }


def get_games_page(tag_id, start):
    """Ask Steam for up to 1,000 released games with this tag."""
    query = {
        "query": {
            "start": start,
            "count": PAGE_SIZE,
            "sort": 2,    # a fixed order, so no game is repeated or missed
            "filters": {
                "released_only": True,
                "type_filters": {"include_games": True},
                "tagids_must_match": [{"tagids": [tag_id]}],
            },
        },
        "context": {"language": "english", "country_code": "US"},
        "data_request": {
            "include_reviews": True,
            "include_release": True,
            "include_basic_info": True,
            "include_tag_count": 5,
        },
    }
    data = get_json(GAMES_URL, {"input_json": json.dumps(query)})
    page = data.get("response", {})
    if "metadata" not in page:
        raise RuntimeError("Steam returned an empty game list. Try again later.")
    return page


def get_games_by_tag(tag_id, tag_names):
    """Return every released game with this tag, one page at a time."""
    games = []
    start = 0
    total = 1    # not known yet, but above 0 so the loop runs once
    while start < total:
        page = get_games_page(tag_id, start)
        total = page["metadata"].get("total_matching_records", 0)
        games += [to_game(item, tag_names) for item in page.get("store_items", [])]
        start += PAGE_SIZE
        print(f"  Checked {min(start, total)} of {total} games")
    return games


# ---- Reviews ----

def get_reviews(app_id, review_type, count=100):
    """Return up to 100 English reviews as [{"id": ..., "text": ...}]."""
    query = {
        "appid": app_id,
        "filter": 0,       # most helpful first
        "day_range": 0,    # from any date, not only the last 30 days
        "languages": ["english"],
        "review_type": review_type,
        "num_per_page": count,
    }
    data = get_json(REVIEWS_URL, {"input_json": json.dumps(query)})
    reviews = data.get("response", {}).get("reviews", [])
    return [
        {"id": str(review["recommendationid"]), "text": review["review"]}
        for review in reviews
        if review["review"].strip()    # skip reviews with no words
    ]