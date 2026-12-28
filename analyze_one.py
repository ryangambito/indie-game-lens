"""Analyzes one game: python analyze_one.py APP_ID NUMBER_OF_REVIEWS"""
import sys

from analyzer import analyze, build_reviews_text, check_analysis
from steam_client import NEGATIVE, POSITIVE, get_reviews

app_id = int(sys.argv[1])    # sys.argv is like PHP's $argv
count = int(sys.argv[2])     # how many negative, and how many positive

negative = get_reviews(app_id, NEGATIVE, count)
positive = get_reviews(app_id, POSITIVE, count)
print(f"Sending {len(negative)} negative and {len(positive)} positive reviews")

analysis, tokens = analyze(build_reviews_text(f"Steam app {app_id}", negative, positive))
checked = check_analysis(analysis, negative, positive)
texts = {review["id"]: review["text"] for review in negative + positive}

for title, before, after in [
    ("COMPLAINTS", analysis.complaints, checked.complaints),
    ("STRENGTHS", analysis.strengths, checked.strengths),
]:
    print(f"\n{title} (kept {len(after)} of {len(before)})")
    for theme in after:
        print(f"- {theme.summary} ({len(theme.review_ids)} reviews)")
        # Show two of the cited reviews, so you can check Claude's claim.
        for review_id in theme.review_ids[:2]:
            print(f"    [{review_id}] {' '.join(texts[review_id].split())[:300]}")

print(f"\nCore appeal {checked.core_appeal}, fixability {checked.fixability}")
print(checked.reason)
print("Tokens used:", tokens)