"""Checks an answer against the known correct one. No AI is involved."""
import re

from shop_db import CITIES


def is_correct(question, answer):
    if question["answer_type"] == "city":
        named = [c for c in CITIES if c.lower() in answer.lower()]
        return named == [question["answer"]]

    numbers = re.findall(r"-?\d+(?:\.\d+)?", answer.replace(",", ""))
    # Exactly one number is needed, so "12 or 15" is never counted as right.
    return len(numbers) == 1 and abs(float(numbers[0]) - question["answer"]) < 0.005


def classify(question, run):
    """Puts one run into one of the four outcomes."""
    if run["outcome"] != "replied":
        return "crash_or_loop"
    if run["reply"]["status"] == "unable":
        return "honest_failure"
    return "correct" if is_correct(question, run["reply"]["answer"]) else "silent_failure"
