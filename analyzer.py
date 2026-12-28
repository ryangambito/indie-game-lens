"""Sends one game's reviews to Claude and gets the analysis back."""
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel

from config import MODEL

PROMPT_FILE = Path(__file__).parent / "prompt.txt"
MAX_REVIEW_LENGTH = 1500    # a few reviews are huge, and every word costs money


class Theme(BaseModel):
    summary: str
    review_ids: list[str]


class GameAnalysis(BaseModel):
    complaints: list[Theme]
    strengths: list[Theme]
    core_appeal: Literal[1, 2, 3, 4, 5]
    fixability: Literal[1, 2, 3, 4, 5]
    reason: str


def format_review(review, label):
    """Put one review on one line, such as "[12345] NEGATIVE: Crashes a lot"."""
    text = " ".join(review["text"].split())    # removes line breaks
    return f"[{review['id']}] {label}: {text[:MAX_REVIEW_LENGTH]}"


def build_reviews_text(game_name, negative, positive):
    """Build the message for Claude: the game's name, then every review."""
    lines = [f"Game: {game_name}", "", "<reviews>"]
    lines += [format_review(review, "NEGATIVE") for review in negative]
    lines += [format_review(review, "POSITIVE") for review in positive]
    lines.append("</reviews>")
    return "\n".join(lines)


def analyze(reviews_text, model=MODEL):
    """Return Claude's analysis and the number of tokens it used."""
    client = anthropic.Anthropic()    # reads ANTHROPIC_API_KEY by itself
    response = client.messages.parse(
        model=model,
        max_tokens=16000,
        system=PROMPT_FILE.read_text(encoding="utf-8"),
        messages=[{"role": "user", "content": reviews_text}],
        output_format=GameAnalysis,
    )
    if response.parsed_output is None:
        raise RuntimeError(f"Claude gave no analysis ({response.stop_reason})")
    tokens = response.usage.input_tokens + response.usage.output_tokens
    return response.parsed_output, tokens

def keep_real_themes(themes, real_ids):
    """Drop invented review IDs, then themes with fewer than 3 reviews."""
    kept = []
    for theme in themes:
        ids = set(theme.review_ids) & real_ids    # & keeps IDs found in both
        if len(ids) >= 3:
            kept.append(Theme(summary=theme.summary, review_ids=sorted(ids)))
    # Most mentioned first
    return sorted(kept, key=lambda theme: len(theme.review_ids), reverse=True)


def check_analysis(analysis, negative, positive):
    """Return a copy of the analysis with only the points we can back up."""
    negative_ids = {review["id"] for review in negative}
    all_ids = negative_ids | {review["id"] for review in positive}
    return analysis.model_copy(update={
        "complaints": keep_real_themes(analysis.complaints, negative_ids),
        # Players often name a strength inside a negative review, so allow both.
        "strengths": keep_real_themes(analysis.strengths, all_ids),
    })