"""Saves the results as a CSV file that opens in Excel or Google Sheets."""
import csv
from datetime import datetime
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "output"


def safe(value):
    """Stop a spreadsheet from running text from strangers as a formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def format_price(cents):
    """Turn 359 into "$3.59"."""
    if cents is None:
        return "Not for sale"
    if cents == 0:
        return "Free"
    return f"${cents / 100:.2f}"


def format_themes(themes):
    """Put each point on its own line, such as "Crashes often (24 reviews)"."""
    return "\n".join(f"{theme['summary']} ({theme['count']} reviews)" for theme in themes)


def to_row(game):
    """Turn one game into one row of the table. The keys become the headers."""
    return {
        "Game name": game["name"],
        "Genre and tags": ", ".join(game["tags"]),
        "Description": game["description"],
        "Price": format_price(game["price"]),
        "Number of reviews": game["reviews"],
        "% positive": game["rating"],
        "Repeated complaints": format_themes(game.get("complaints", [])),
        "Strengths despite flaws": format_themes(game.get("strengths", [])),
        "Opportunity score": game.get("score", ""),
        "Reason": game.get("reason", ""),
        "Game link": f"https://store.steampowered.com/app/{game['app_id']}/",
    }


def export_csv(games, tag_name):
    """Write the games to output/ and return the file's path."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    name = tag_name.lower().replace(" ", "-").replace("/", "-")
    path = OUTPUT_DIR / f"{name}-{datetime.now():%Y-%m-%d-%H%M}.csv"

    # Highest score first. Games without a score, from --no-analysis, stay in order.
    games = sorted(games, key=lambda game: game.get("score", 0), reverse=True)
    rows = [to_row(game) for game in games]
    # utf-8-sig helps Excel show special characters correctly.
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({header: safe(value) for header, value in row.items()})
    return path