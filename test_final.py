import json

from faults import FAULTS
from run_final import MODELS, load, plan
from agents import AGENTS
from summarise import build, interval


def fake_runs():
    """basic always fails silently, careful_prompt half the time, code_checks never."""
    result = {"basic": lambda i: "silent_failure", "code_checks": lambda i: "honest_failure",
              "careful_prompt": lambda i: "silent_failure" if i % 2 else "correct"}
    return [
        {"model": m, "agent": a, "condition": c, "question_id": f"q{i}", "seconds": 2.0, "tool_calls_made": 1,
         "result": "correct" if c == "clean" else result[a](i), "fired": c != "clean"}
        for m in MODELS for a in AGENTS for c in ["clean"] + FAULTS for i in range(20) for _ in range(3)
    ]


def test_the_plan_has_2520_different_runs():
    questions = [{"id": f"q{i}"} for i in range(20)]
    keys = {(m, s, a, f, q["id"]) for m, s, a, f, q in plan(questions)}
    assert len(plan(questions)) == len(keys) == 2520


def test_summary_numbers():
    text = build(fake_runs())
    assert "2,520 of 2,520 runs" in text and "Unfinished" not in text
    assert "| basic | 0% | 0% | **100%** | 100% to 100% | 0% |" in text
    assert "| code_checks | 0% | 100% | **0%** | 0% to 0% | 0% |" in text
    assert "| careful_prompt minus basic | -50 |" in text


def test_unfinished_results_are_flagged():
    assert "do not quote" in build(fake_runs()[:-1])


def test_interval_contains_the_mean():
    low, high = interval([0, 0, 1, 1])
    assert low <= 0.5 <= high


def test_a_half_written_line_is_skipped(tmp_path):
    path = tmp_path / "runs.jsonl"
    path.write_text(json.dumps({"a": 1}) + '\n{"a": ', encoding="utf-8")
    assert load(path) == [{"a": 1}]
