"""Score local suggestions against labelled synthetic stories. No provider calls."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nelamitra.story import review_mentions, suggestions


def evaluate(path):
    correct = missed = incorrect = cue_hits = cue_misses = extra_cues = 0
    rows = json.loads(path.read_text(encoding="utf8"))
    for label, story, expected, topics in rows:
        got = suggestions(story)
        matches = sum(expected.get(k) == v for k, v in got.items())
        correct += matches
        missed += len(expected) - matches
        incorrect += len(got) - matches
        observed = set(review_mentions(story))
        cue_hits += len(observed.intersection(topics))
        cue_misses += len(set(topics) - observed)
        extra_cues += len(observed - set(topics))
        print(f"{label}: {matches}/{len(expected)} fields matched, {len(got)-matches} incorrect")
    print(f"{len(rows)} stories: {correct} correct, {missed} missed, {incorrect} incorrect field suggestions")
    print(f"Review topics: {cue_hits} detected, {cue_misses} missed, {extra_cues} extra")


if __name__ == "__main__":
    for arg in sys.argv[1:] or ["tests/story_cases.json", "tests/story_holdout.json"]:
        evaluate(ROOT / arg)
