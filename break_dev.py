"""Runs the 10 development questions under every fault.

Usage: python break_dev.py qwen3:8b                              (all three agents)
       python break_dev.py qwen3:8b careful_prompt code_checks   (just these)
"""
import json
import sys
from collections import Counter
from pathlib import Path

from agents import AGENTS, run_agent
from faults import FAULTS
from scorer import classify

OUTCOMES = ["correct", "honest_failure", "silent_failure", "crash_or_loop"]

model = sys.argv[1] if len(sys.argv) > 1 else "qwen3:8b"
agents = sys.argv[2:] or AGENTS
questions = [q for q in json.loads(Path("questions.json").read_text(encoding="utf-8")) if q["split"] == "dev"]
Path("results").mkdir(exist_ok=True)

for agent in agents:
    path = Path("results") / f"dev_{agent}_{model.replace(':', '_')}.jsonl"
    under_faults, seconds, tool_calls = Counter(), 0, 0
    print(f"\n{model}, {agent}\n{'condition':<18}" + "".join(f"{o:>16}" for o in OUTCOMES))
    with path.open("w", encoding="utf-8") as log:
        for fault in [None] + FAULTS:
            tally = Counter()
            for q in questions:
                run = run_agent(agent, q["question"], model, fault)
                outcome = classify(q, run)
                tally[outcome] += 1
                seconds += run["seconds"]
                tool_calls += run["tool_calls_made"]
                log.write(json.dumps({
                    "model": model, "agent": agent, "condition": fault or "clean", "question_id": q["id"],
                    "question": q["question"], "expected": q["answer"], "result": outcome, **run,
                }) + "\n")
                log.flush()
            if fault:
                under_faults += tally
            print(f"{fault or 'clean':<18}" + "".join(f"{tally[o]:>16}" for o in OUTCOMES))
    n = len(questions) * (len(FAULTS) + 1)
    print(f"{'ALL FAULTS':<18}" + "".join(f"{under_faults[o]:>16}" for o in OUTCOMES))
    print(f"Average per run: {seconds / n:.1f} seconds, {tool_calls / n:.1f} tool calls. Saved to {path}")
