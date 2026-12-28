"""These tests never call Steam. A fake requests.get gives the answers."""
import json
import os
import time
from datetime import date

import pytest

import steam_client


class FakeResponse:
    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"error {self.status_code}")


@pytest.fixture
def steam(monkeypatch, tmp_path):
    """Replace Steam, the cache folder and waiting. Tests fill in the answers."""
    class Steam:
        answers = []    # what Steam will reply, in order
        calls = []      # what we asked
        waits = []      # how long we would have waited

    fake = Steam()
    fake.answers, fake.calls, fake.waits = [], [], []

    def fake_get(url, params, timeout):
        fake.calls.append(params)
        return fake.answers.pop(0)

    monkeypatch.setattr(steam_client.requests, "get", fake_get)
    monkeypatch.setattr(steam_client.time, "sleep", fake.waits.append)
    monkeypatch.setattr(steam_client, "CACHE_DIR", tmp_path / "cache")
    return fake


def test_second_call_uses_the_saved_answer(steam):
    steam.answers = [FakeResponse({"a": 1})]
    assert steam_client.get_json("url", {"x": 1}) == {"a": 1}
    assert steam_client.get_json("url", {"x": 1}) == {"a": 1}
    assert len(steam.calls) == 1


def test_old_answer_is_fetched_again(steam):
    steam.answers = [FakeResponse({"a": 1}), FakeResponse({"a": 2})]
    steam_client.get_json("url", {})
    two_days_ago = time.time() - 2 * 24 * 60 * 60
    os.utime(steam_client.cache_path("url", {}), (two_days_ago, two_days_ago))
    assert steam_client.get_json("url", {}) == {"a": 2}


def test_damaged_file_is_fetched_again(steam):
    steam.answers = [FakeResponse({"a": 1}), FakeResponse({"a": 2})]
    steam_client.get_json("url", {})
    steam_client.cache_path("url", {}).write_text('{"a":')
    assert steam_client.get_json("url", {}) == {"a": 2}


def test_empty_answer_is_not_saved(steam):
    steam.answers = [FakeResponse({}), FakeResponse({"a": 1})]
    assert steam_client.get_json("url", {}) == {}
    assert steam_client.get_json("url", {}) == {"a": 1}


def test_empty_game_list_is_an_error_and_not_saved(steam):
    steam.answers = [FakeResponse({"response": {}})]
    with pytest.raises(RuntimeError, match="empty game list"):
        steam_client.get_games_by_tag(4328, {})
    assert not steam_client.CACHE_DIR.exists()


def test_waits_longer_after_each_429(steam):
    steam.answers = [FakeResponse({}, 429), FakeResponse({}, 429), FakeResponse({"a": 1})]
    assert steam_client.get_json("url", {}) == {"a": 1}
    assert steam.waits == [1, 10, 1, 30, 1]


def test_gives_up_after_three_retries(steam):
    steam.answers = [FakeResponse({}, 429)] * 4
    with pytest.raises(RuntimeError, match="too many requests"):
        steam_client.get_json("url", {})
    assert len(steam.calls) == 4


def test_other_errors_stop_and_are_not_saved(steam):
    steam.answers = [FakeResponse({"oops": 1}, 500)]
    with pytest.raises(RuntimeError, match="500"):
        steam_client.get_json("url", {})
    assert not steam_client.cache_path("url", {}).exists()


def test_reviewers_are_never_saved(steam):
    review = {"recommendationid": 7, "review": "Too short", "author": {"steamid": "765"}}
    empty = {"recommendationid": 8, "review": "  ", "author": {"steamid": "766"}}
    steam.answers = [FakeResponse({"response": {"reviews": [review, empty]}})]
    reviews = steam_client.get_reviews(10, steam_client.NEGATIVE)
    assert reviews == [{"id": "7", "text": "Too short"}]
    saved = "".join(file.read_text() for file in steam_client.CACHE_DIR.iterdir())
    assert "Too short" in saved
    assert "steamid" not in saved


def test_reads_every_page_of_games(steam):
    paid = {
        "appid": 1, "name": "Paid", "tagids": [4328, 999999],
        "reviews": {"summary_filtered": {"review_count": 485, "percent_positive": 30}},
        "best_purchase_option": {"final_price_in_cents": "359"},
        "release": {"steam_release_date": 1736294400},
        "basic_info": {"short_description": "Build a city."},
    }
    free = {"appid": 2, "name": "Free", "is_free": True, "is_early_access": True}
    metadata = {"total_matching_records": 1001}
    steam.answers = [
        FakeResponse({"response": {"metadata": metadata, "store_items": [paid]}}),
        FakeResponse({"response": {"metadata": metadata, "store_items": [free]}}),
    ]
    games = steam_client.get_games_by_tag(4328, {4328: "City Builder"})

    assert games[0] == {
        "app_id": 1, "name": "Paid", "description": "Build a city.",
        "tags": ["City Builder"], "price": 359, "reviews": 485, "rating": 30,
        "early_access": False, "released": date(2025, 1, 8),
    }
    assert (games[1]["price"], games[1]["early_access"]) == (0, True)
    starts = [json.loads(call["input_json"])["query"]["start"] for call in steam.calls]
    assert starts == [0, 1000]