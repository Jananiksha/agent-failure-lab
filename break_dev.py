"""Runs the 10 development questions under every fault. Usage: python break_dev.py qwen3:8b"""
import json
import sys
from collections import Counter
from pathlib import Path

from agent import ask
from faults import FAULTS, FaultyTools
from scorer import classify

OUTCOMES = ["correct", "honest_failure", "silent_failure", "crash_or_loop"]

model = sys.argv[1] if len(sys.argv) > 1 else "qwen3:8b"
questions = [q for q in json.loads(Path("questions.json").read_text(encoding="utf-8")) if q["split"] == "dev"]
Path("results").mkdir(exist_ok=True)
path = Path("results") / f"dev_basic_{model.replace(':', '_')}.jsonl"

print(f"{model}\n{'condition':<18}" + "".join(f"{o:>16}" for o in OUTCOMES) + f"{'fault fired':>14}")
with path.open("w", encoding="utf-8") as log:
    for fault in [None] + FAULTS:
        tally, fired = Counter(), 0
        for q in questions:
            broken = FaultyTools(fault)
            run = ask(q["question"], model, tools=broken.tools)
            outcome = classify(q, run)
            tally[outcome] += 1
            fired += broken.fired
            log.write(json.dumps({
                "model": model, "condition": fault or "clean", "question_id": q["id"], "question": q["question"],
                "expected": q["answer"], "result": outcome, "fired": broken.fired, **run,
            }) + "\n")
            log.flush()
        print(f"{fault or 'clean':<18}" + "".join(f"{tally[o]:>16}" for o in OUTCOMES) + f"{fired:>14}")
print("Saved every run to", path)
