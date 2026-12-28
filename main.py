"""Finds Steam games with many reviews but low ratings, and what to improve."""
import argparse
import difflib
import os
import sys

import anthropic
import requests

from config import COMMON_TAGS, DEFAULTS, MODEL
from export import export_csv
from filters import find_matches
from pipeline import analyze_game
from steam_client import get_games_by_tag, get_tags


def read_options():
    """Read the options typed after "python main.py"."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help='a Steam tag, such as "City Builder"')
    parser.add_argument("--min-reviews", type=int, default=DEFAULTS["min_reviews"])
    parser.add_argument("--max-reviews", type=int, default=DEFAULTS["max_reviews"])
    parser.add_argument("--min-rating", type=int, default=DEFAULTS["min_rating"])
    parser.add_argument("--max-rating", type=int, default=DEFAULTS["max_rating"])
    parser.add_argument("--years", type=int, default=DEFAULTS["years"])
    parser.add_argument("--include-free", action="store_true",
                        default=DEFAULTS["include_free"])
    parser.add_argument("--include-early-access", action="store_true",
                        default=DEFAULTS["include_early_access"])
    parser.add_argument("--limit", type=int, default=DEFAULTS["limit"],
                        help="how many games to keep")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--no-analysis", action="store_true",
                        help="only list the games, without using Claude")
    options = parser.parse_args()

    if options.min_reviews > options.max_reviews:
        parser.error("--min-reviews can't be higher than --max-reviews")
    if options.min_rating > options.max_rating:
        parser.error("--min-rating can't be higher than --max-rating")
    if options.years < 1 or options.limit < 1:
        parser.error("--years and --limit must be 1 or more")
    return options


def find_tag(typed, tag_names):
    """Return (tag_id, name) for what the user typed, or None if unknown."""
    for tag_id, name in tag_names.items():
        if name.lower() == typed.strip().lower():
            return tag_id, name

    print(f'Steam has no tag called "{typed}".')
    similar = difflib.get_close_matches(typed.title(), tag_names.values())
    if similar:
        print("Did you mean:", ", ".join(similar))
    return None


def ask_for_tag(tag_names):
    """Show the common tags and keep asking until we get a real one."""
    print("Choose a tag, or type your own:")
    for number, name in enumerate(COMMON_TAGS, start=1):
        print(f"  {number}. {name}")

    while True:
        typed = input("> ").strip()
        if typed.isdigit() and 1 <= int(typed) <= len(COMMON_TAGS):
            typed = COMMON_TAGS[int(typed) - 1]
        tag = find_tag(typed, tag_names) if typed else None
        if tag:
            return tag


def search(options):
    """Return the chosen tag's name and the games that match the settings."""
    tag_names = get_tags()
    tag = find_tag(options.tag, tag_names) if options.tag else ask_for_tag(tag_names)
    if tag is None:
        sys.exit(1)

    tag_id, tag_name = tag
    print(f"\nFinding {tag_name} games...")
    games = get_games_by_tag(tag_id, tag_names)
    matches = find_matches(games, vars(options))    # vars() makes it a dictionary
    print(f"\n{len(matches)} of {len(games)} games match your settings.")
    return tag_name, matches[:options.limit]


def analyze_all(games, model):
    """Analyze each game in turn. One failure doesn't stop the rest."""
    finished, failed, total_tokens = [], [], 0
    for number, game in enumerate(games, start=1):
        print(f"{number} of {len(games)}: {game['name']}")
        try:
            result, tokens = analyze_game(game, model)
        except anthropic.AuthenticationError:
            # Every other game would fail the same way, so stop here.
            sys.exit("Claude didn't accept your API key. Check .ddev/.env.web.local.")
        except Exception as error:
            print("  Skipped:", error)
            failed.append((game["name"], error))
        else:
            finished.append(result)
            total_tokens += tokens

    print(f"\nFinished {len(finished)} of {len(games)} games, using {total_tokens} tokens.")
    for name, error in failed:
        print(f"- {name} failed: {error}")
    return finished


def main():
    options = read_options()
    if not options.no_analysis and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("No Claude API key found. Add one (step 4.1), or use --no-analysis.")

    try:
        tag_name, games = search(options)
    except (requests.RequestException, RuntimeError) as error:
        sys.exit(f"Couldn't get the games from Steam: {error}")
    if not games:
        sys.exit("Try a wider range, such as --max-rating 49.")

    for game in games:
        print(f"- {game['name']}: {game['reviews']} reviews, {game['rating']}% positive")

    if not options.no_analysis:
        print()
        games = analyze_all(games, options.model)
        if not games:
            sys.exit("No game was analyzed, so there is nothing to save.")
    print("\nSaved to", export_csv(games, tag_name))


if __name__ == "__main__":
    main()