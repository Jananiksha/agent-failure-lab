"""Runs the 10 development questions with nothing broken. Usage: python run_dev.py qwen3:8b"""
import json
import sys
from pathlib import Path

from agent import ask
from scorer import is_correct

model = sys.argv[1] if len(sys.argv) > 1 else "qwen3:8b"
questions = [q for q in json.loads(Path("questions.json").read_text(encoding="utf-8")) if q["split"] == "dev"]

right, seconds = 0, 0
for q in questions:
    run = ask(q["question"], model)
    reply = run["reply"] or {"status": run["outcome"], "answer": "", "reason": ""}
    ok = reply["status"] == "answered" and is_correct(q, reply["answer"])
    right += ok
    seconds += run["seconds"]
    print(f"{'RIGHT' if ok else 'WRONG'} {q['id']} {run['seconds']:>5}s | {q['question']}")
    print(f"      expected {q['answer']} | got {reply['status']}: {reply['answer']}")
    if not ok:
        for c in run["calls"]:
            print("      tool:", c["tool"], c["args"], "->", str(c["output"])[:150])
        print("      reason:", reply["reason"])

print(f"\n{model}: {right} of {len(questions)} right, {seconds / len(questions):.1f} seconds per question")
