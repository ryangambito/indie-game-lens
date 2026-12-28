"""Compares two models without showing which is which: python compare_models.py APP_ID"""
import random
import sys

from analyzer import analyze, build_reviews_text, check_analysis
from steam_client import NEGATIVE, POSITIVE, get_reviews

MODELS = ["claude-haiku-5-5", "claude-sonnet-5-6"]

app_id = int(sys.argv[1])
negative = get_reviews(app_id, NEGATIVE)
positive = get_reviews(app_id, POSITIVE)
reviews_text = build_reviews_text(f"Steam app {app_id}", negative, positive)

random.shuffle(MODELS)    # so you can't guess from the order
for letter, model in zip("AB", MODELS):
    analysis, tokens = analyze(reviews_text, model)
    checked = check_analysis(analysis, negative, positive)
    print(f"\n===== Answer {letter} =====")
    for title, themes in [("Complaints", checked.complaints), ("Strengths", checked.strengths)]:
        print(title)
        for theme in themes:
            print(f"- {theme.summary} ({len(theme.review_ids)} reviews)")
    print(f"Core appeal {checked.core_appeal}, fixability {checked.fixability}")
    print(checked.reason)

input("\nWrite down which answer is better, then press Enter to see the models.")
for letter, model in zip("AB", MODELS):
    print(f"Answer {letter} was {model}")