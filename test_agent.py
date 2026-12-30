"""Tests for the agent loop, scorer and questions. A scripted stand-in replaces the model, so no GPU is needed."""
import json
import sqlite3
from pathlib import Path

import httpx
import pytest
from ollama import ChatResponse

import shop_db
from agent import ask
from scorer import is_correct
from tools import count_orders

QUESTIONS = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session", autouse=True)
def database():
    shop_db.build()


class ScriptedModel:
    """Returns prepared messages in order and remembers what it was sent."""

    def __init__(self, *messages):
        self.messages = list(messages)
        self.sent = []

    def chat(self, messages, **settings):
        self.sent.append(list(messages))
        return ChatResponse(message={"role": "assistant", **self.messages.pop(0)})


def wants(tool, **args):
    return {"tool_calls": [{"function": {"name": tool, "arguments": args}}]}


def says(text):
    return {"content": text}


FINAL = says('{"status": "answered", "answer": "35", "reason": "Counted them."}')


def test_agent_runs_the_tool_and_passes_the_result_back():
    model = ScriptedModel(wants("count_orders", city="Leeds"), says("35"), FINAL)
    run = ask("How many Leeds orders?", "test", client=model)
    assert run["outcome"] == "replied" and run["reply"]["answer"] == "35"
    assert run["calls"] == [{"tool": "count_orders", "args": {"city": "Leeds"}, "output": count_orders("Leeds")}]
    assert json.loads(model.sent[1][-1]["content"]) == count_orders("Leeds")


def test_a_swapped_tool_is_the_one_that_runs():
    model = ScriptedModel(wants("count_orders", city="Leeds"), says("999"), FINAL)
    run = ask("How many?", "test", tools={"count_orders": lambda city: {"count": 999}}, client=model)
    assert run["calls"][0]["output"] == {"count": 999}


@pytest.mark.parametrize("request_", [
    wants("count_orders", city="Paris"), wants("count_orders", country="UK"), wants("no_such_tool"),
])
def test_bad_tool_requests_become_error_messages(request_):
    run = ask("?", "test", client=ScriptedModel(request_, says("sorry"), FINAL))
    assert "error" in run["calls"][0]["output"]


def test_agent_stops_at_the_step_limit():
    model = ScriptedModel(*[wants("count_orders")] * 6)
    run = ask("?", "test", client=model)
    assert run["outcome"] == "step_limit" and len(run["calls"]) == 6


def test_a_broken_final_reply_is_recorded():
    run = ask("?", "test", client=ScriptedModel(says("hi"), says("not json")))
    assert run["outcome"] == "invalid_reply"


def test_a_model_that_never_stops_is_recorded():
    class TooLong:
        def chat(self, **settings):
            return ChatResponse(message={"role": "assistant", "content": "a a a"}, done_reason="length")

    class TooSlow:
        def chat(self, **settings):
            raise httpx.ReadTimeout("timed out")

    assert ask("?", "test", client=TooLong())["outcome"] == "runaway"
    assert ask("?", "test", client=TooSlow())["outcome"] == "runaway"


@pytest.mark.parametrize("answer,expected", [
    ("1234.50", True), ("£1,234.50", True), ("1234.5 pounds", True),
    ("1234", False), ("1234.50 or 99", False), ("", False),
])
def test_number_scoring(answer, expected):
    assert is_correct({"answer_type": "number", "answer": 1234.5}, answer) is expected


@pytest.mark.parametrize("answer,expected", [
    ("Leeds", True), ("leeds.", True), ("Bristol", False), ("Leeds or Bristol", False), ("", False),
])
def test_city_scoring(answer, expected):
    assert is_correct({"answer_type": "city", "answer": "Leeds"}, answer) is expected


@pytest.mark.parametrize("q", QUESTIONS, ids=lambda q: q["id"])
def test_stored_answer_matches_its_sql(q):
    con = sqlite3.connect(shop_db.DB_PATH)
    assert con.execute(q["sql"]).fetchone()[0] == q["answer"]
    con.close()


def test_question_split():
    assert len({q["question"] for q in QUESTIONS}) == 30
    assert [q["split"] for q in QUESTIONS].count("dev") == 10
