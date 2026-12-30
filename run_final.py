"""The final run on the 20 locked questions. Safe to stop and restart: finished runs are kept.

Usage: python run_final.py
"""
import json
import platform
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

import ollama

import shop_db
from agents import AGENTS, run_agent
from faults import FAULTS
from scorer import classify

MODELS = ["qwen3:8b", "llama3.1:8b"]
SEEDS = [1, 2, 3]
PATH = Path("results/final.jsonl")
KEY = ("model", "seed", "agent", "condition", "question_id")


def command(*args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def load(path=PATH):
    """Read finished runs, ignoring a half-written last line."""
    runs = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                runs.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return runs


def plan(questions):
    return [
        (model, seed, agent, fault, q)
        for model in MODELS for seed in SEEDS for agent in AGENTS for fault in [None] + FAULTS for q in questions
    ]


def main():
    changed = command("git", "status", "--porcelain", "--", "*.py", "questions.json", "DESIGN.md")
    commit = command("git", "rev-parse", "HEAD")
    if changed or not commit:
        sys.exit(f"Commit the code, questions and design first, so the test is locked.\n{changed}")

    shop_db.build()
    questions = [q for q in json.loads(Path("questions.json").read_text(encoding="utf-8")) if q["split"] == "test"]
    runs = load()
    done = {tuple(r[k] for k in KEY) for r in runs}
    PATH.parent.mkdir(exist_ok=True)
    PATH.write_text("".join(json.dumps(r) + "\n" for r in runs), encoding="utf-8")

    Path("results/environment.json").write_text(json.dumps({
        "python": platform.python_version(),
        "system": platform.platform(),
        "packages": {p: version(p) for p in ("ollama", "pydantic")},
        "ollama": command("ollama", "--version"),
        "gpu": command("nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"),
        "models": {m.model: m.digest for m in ollama.list().models if m.model in MODELS},
    }, indent=2), encoding="utf-8")

    todo = [p for p in plan(questions) if (p[0], p[1], p[2], p[3] or "clean", p[4]["id"]) not in done]
    print(f"{len(done)} runs already done, {len(todo)} to go")
    start = time.time()
    with PATH.open("a", encoding="utf-8") as log:
        for i, (model, seed, agent, fault, q) in enumerate(todo, 1):
            run = run_agent(agent, q["question"], model, fault, seed)
            log.write(json.dumps({
                "model": model, "seed": seed, "agent": agent, "condition": fault or "clean",
                "question_id": q["id"], "question": q["question"], "expected": q["answer"],
                "result": classify(q, run), "commit": commit, **run,
            }) + "\n")
            log.flush()
            if i % 20 == 0 or i == len(todo):
                left = (time.time() - start) / i * (len(todo) - i) / 60
                # No scores are shown here, so nobody is tempted to stop early or change things.
                print(f"{i}/{len(todo)} done, about {left:.0f} minutes left ({model}, {agent})")
    print("Finished. Now run: python summarise.py")


if __name__ == "__main__":
    main()
