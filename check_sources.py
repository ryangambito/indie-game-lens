import json
import time

import requests

TAG = "City Builder"


def get_json(url, params):
    """Call a web address and return its answer as Python data."""
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()   # stop here if the site returned an error
    time.sleep(1)                 # be polite: one call per second
    return response.json()


def get_reviews(app_id, **options):
    """Ask Steam for one game's reviews. Options change what comes back."""
    query = {"appid": app_id, "filter": 0, "day_range": 0, **options}
    data = get_json(
        "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/",
        {"input_json": json.dumps(query)},
    )
    return data.get("response", {})


# 1. SteamSpy: which games have this tag?
games = get_json("https://steamspy.com/api.php", {"request": "tag", "tag": TAG})
print(f"SteamSpy found {len(games)} games tagged {TAG}")
app_id, first_game = next(iter(games.items()))
print("Fields:", list(first_game))

# 2. Steam reviews: totals for all languages, then English negative reviews
totals = get_reviews(int(app_id), languages=["all"], review_type=0)
print("Totals:", totals.get("query_summary"))
negative = get_reviews(int(app_id), languages=["english"], review_type=2, num_per_page=5)
for review in negative.get("reviews", []):
    print("-", review["recommendationid"], review["review"][:80])

# 3. Steam store: description, price and release date
details = get_json(
    "https://store.steampowered.com/api/appdetails",
    {"appids": app_id, "cc": "us", "l": "english"},
)
store = details[app_id].get("data", {})
print("Description:", store.get("short_description"))
print("Price:", store.get("price_overview"))
print("Release date:", store.get("release_date"))
