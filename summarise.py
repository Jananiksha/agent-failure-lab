"""Builds results/summary.md from the saved runs. No model needed. Usage: python summarise.py"""
import random
from collections import defaultdict
from pathlib import Path

from agents import AGENTS
from faults import FAULTS
from run_final import MODELS, load

OUTCOMES = ["correct", "honest_failure", "silent_failure", "crash_or_loop"]


def rate(runs, outcome):
    return sum(r["result"] == outcome for r in runs) / len(runs)


def by_question(runs, outcome):
    groups = defaultdict(list)
    for r in runs:
        groups[r["question_id"]].append(r)
    return {q: rate(g, outcome) for q, g in groups.items()}


def interval(values, rounds=10000):
    """95% bootstrap interval for the mean of one value per question."""
    rng = random.Random(0)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(rounds))
    return means[int(rounds * 0.025)], means[int(rounds * 0.975) - 1]


def pct(x):
    return f"{100 * x:.0f}%"


def points(x):
    return f"{100 * x:+.0f}"


def build(runs):
    expected = len(MODELS) * len(AGENTS) * (len(FAULTS) + 1) * 20 * 3
    lines = ["# Results", "", f"{len(runs):,} of {expected:,} runs.", ""]
    if len(runs) != expected:
        lines += ["**Unfinished run: do not quote these numbers.**", ""]

    for model in MODELS:
        mine = [r for r in runs if r["model"] == model]
        pick = lambda agent, faults: [r for r in mine if r["agent"] == agent and (r["condition"] != "clean") == faults]
        agents = [a for a in AGENTS if pick(a, True) and pick(a, False)]
        if not agents:
            continue

        lines += [f"## {model}", "", "### When tools break (all 6 faults)", "",
                  "| Agent | Correct | Honest failure | Silent failure | 95% range | Crash or loop |",
                  "|---|---|---|---|---|---|"]
        for a in agents:
            broken = pick(a, True)
            low, high = interval(list(by_question(broken, "silent_failure").values()))
            c, h, s, x = (pct(rate(broken, o)) for o in OUTCOMES)
            lines.append(f"| {a} | {c} | {h} | **{s}** | {pct(low)} to {pct(high)} | {x} |")

        lines += ["", "### Change in silent failures, in percentage points", "",
                  "| Comparison | Change | 95% range |", "|---|---|---|"]
        for new, old in [("careful_prompt", "basic"), ("code_checks", "careful_prompt")]:
            if new in agents and old in agents:
                n, o = by_question(pick(new, True), "silent_failure"), by_question(pick(old, True), "silent_failure")
                gaps = [n[q] - o[q] for q in n.keys() & o.keys()]
                low, high = interval(sorted(gaps))
                lines.append(f"| {new} minus {old} | {points(sum(gaps) / len(gaps))} | {points(low)} to {points(high)} |")

        lines += ["", "### When nothing is broken", "",
                  "| Agent | Correct | False alarm | Silent failure | Seconds per run | Tool calls per run |",
                  "|---|---|---|---|---|---|"]
        for a in agents:
            clean = pick(a, False)
            avg = lambda k: sum(r[k] for r in clean) / len(clean)
            lines.append(f"| {a} | {pct(rate(clean, 'correct'))} | {pct(rate(clean, 'honest_failure'))} | "
                         f"{pct(rate(clean, 'silent_failure'))} | {avg('seconds'):.1f} | {avg('tool_calls_made'):.1f} |")

        lines += ["", "### Silent failures by fault", "",
                  "| Fault | " + " | ".join(agents) + " |", "|---|" + "---|" * len(agents)]
        for f in FAULTS:
            cells = [[r for r in pick(a, True) if r["condition"] == f] for a in agents]
            lines.append(f"| {f} | " + " | ".join(pct(rate(c, "silent_failure")) if c else "" for c in cells) + " |")
        lines.append("")

    unfired = sum(r["condition"] != "clean" and not r["fired"] for r in runs)
    lines += ["## Notes", "",
              "- Ranges resample the 20 questions. A range of 0% to 0% means no failure was seen, not that failure is impossible.",
              f"- Runs where the fault never came into play, for example because no tool was called: {unfired}. They are included.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    text = build(load())
    Path("results/summary.md").write_text(text, encoding="utf-8")
    print(text)
