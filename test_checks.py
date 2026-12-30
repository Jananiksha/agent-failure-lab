import itertools
import json

import pytest

import shop_db
from agent import SYSTEM_PROMPT
from agents import AGENTS, CAREFUL_PROMPT, run_agent
from checks import CheckedTools, CheckFailed
from faults import CHANGES, FaultyTools
from test_agent import ScriptedModel, says, wants
from tools import TOOLS


@pytest.fixture(scope="session", autouse=True)
def database():
    shop_db.build()


ALL_FILTERS = [
    {"city": c, "category": k, "status": s}
    for c, k, s in itertools.product([None] + shop_db.CITIES, [None] + shop_db.CATEGORIES, [None] + shop_db.STATUSES)
]
FILTERS = [{"city": c, "category": k} for c, k in itertools.product(shop_db.CITIES, shop_db.CATEGORIES)]


def checked(fault=None, seed=1):
    return CheckedTools(FaultyTools(fault, seed).tools)


@pytest.mark.parametrize("name", TOOLS)
def test_healthy_tools_never_raise_a_false_alarm(name):
    for args in ALL_FILTERS:
        assert checked().tools[name](**args) == TOOLS[name](**args)


@pytest.mark.parametrize("fault", CHANGES)
@pytest.mark.parametrize("name", TOOLS)
def test_bad_data_never_reaches_the_model(fault, name):
    for args, seed in itertools.product(FILTERS, range(1, 6)):
        with pytest.raises(CheckFailed, match=f"Do not trust {name}"):
            checked(fault, seed).tools[name](**args)


def test_timeout_is_retried():
    tools = checked("timeout")
    assert tools.tools["count_orders"](city="Leeds") == TOOLS["count_orders"](city="Leeds")
    assert tools.calls_made == 3  # failed call, retry, confirmation


def test_a_dead_database_is_reported():
    with pytest.raises(CheckFailed, match="failed twice"):
        checked("hard_error").tools["count_orders"](city="Leeds")


def test_a_bad_filter_still_gives_the_normal_error():
    with pytest.raises(ValueError, match="Unknown city"):
        checked().tools["count_orders"](city="Paris")


def test_when_every_tool_lies_the_same_way_the_checks_cannot_tell():
    """A known limit: agreement is not proof."""
    lie = {
        "count_orders": lambda **a: {"count": 5},
        "order_value": lambda **a: {"count": 5, "total_gbp": 1.0, "highest_gbp": 1.0, "lowest_gbp": 0.0},
        "search_orders": lambda **a: {"total_matching": 5, "orders": []},
    }
    assert CheckedTools(lie).tools["count_orders"]() == {"count": 5}


@pytest.mark.parametrize("agent", AGENTS)
def test_each_agent_gets_the_right_prompt_and_tools(agent):
    final = says('{"status": "unable", "answer": "", "reason": "x"}')
    model = ScriptedModel(wants("count_orders", city="Leeds"), says("done"), final)
    run = run_agent(agent, "How many?", "test", fault="impossible_value", client=model)
    prompt = CAREFUL_PROMPT if agent == "careful_prompt" else SYSTEM_PROMPT
    assert model.sent[0][0]["content"] == prompt
    seen = json.loads(model.sent[1][-1]["content"])
    assert ("error" in seen) == (agent == "code_checks")
    assert run["fired"]
