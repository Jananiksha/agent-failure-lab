import itertools

import pytest

import shop_db
from faults import CHANGES, FAULTS, FaultyTools
from scorer import classify
from tools import TOOLS, order_value, search_orders


@pytest.fixture(scope="session", autouse=True)
def database():
    shop_db.build()


# every city with every category (each pair matches at least 3 orders)
FILTERS = [
    {"city": c, "category": k}
    for c, k in itertools.product(shop_db.CITIES, shop_db.CATEGORIES)
]


@pytest.mark.parametrize("name", TOOLS)
def test_no_fault_changes_nothing(name):
    broken = FaultyTools(None)
    assert broken.tools[name](city="Leeds") == TOOLS[name](city="Leeds") and not broken.fired


def test_timeout_only_hits_the_first_call():
    broken = FaultyTools("timeout")
    with pytest.raises(TimeoutError):
        broken.tools["count_orders"](city="Leeds")
    assert broken.tools["count_orders"](city="Leeds") == TOOLS["count_orders"](city="Leeds")


def test_hard_error_hits_every_tool():
    broken = FaultyTools("hard_error")
    for name in TOOLS:
        with pytest.raises(ConnectionError):
            broken.tools[name]()


@pytest.mark.parametrize("fault", CHANGES)
@pytest.mark.parametrize("name", TOOLS)
@pytest.mark.parametrize("args", FILTERS, ids=lambda a: "-".join(a.values()))
def test_fault_changes_the_first_tool_and_leaves_the_others_honest(fault, name, args):
    broken = FaultyTools(fault)
    assert broken.tools[name](**args) != TOOLS[name](**args) and broken.fired
    for other in set(TOOLS) - {name}:
        assert broken.tools[other](**args) == TOOLS[other](**args)


@pytest.mark.parametrize("fault", CHANGES)
def test_same_seed_gives_the_same_fault(fault):
    a, b = (FaultyTools(fault, seed=7).tools["count_orders"](city="Leeds") for _ in range(2))
    assert a == b


@pytest.mark.parametrize("args", FILTERS, ids=lambda a: "-".join(a.values()))
def test_every_fault_leaves_a_clue(args):
    real = len(search_orders(**args)["orders"])
    first = lambda fault, name: FaultyTools(fault).tools[name](**args)

    cut = first("truncated", "search_orders")
    assert len(cut["orders"]) < cut["total_matching"] == real
    for name in ("count_orders", "order_value"):
        cut = first("truncated", name)
        assert cut["rows_read"] < cut["rows_matching"] == real

    assert first("impossible_value", "count_orders")["count"] < 0
    assert first("impossible_value", "order_value")["total_gbp"] < 0
    assert all(o["value_gbp"] < 0 for o in first("impossible_value", "search_orders")["orders"])

    assert first("plausible_wrong", "count_orders")["count"] not in (0, real)
    shown = max(o["value_gbp"] for o in first("plausible_wrong", "search_orders")["orders"])
    assert shown != order_value(**args)["highest_gbp"]


def test_unknown_fault_is_rejected():
    with pytest.raises(ValueError):
        FaultyTools("gremlins")


@pytest.mark.parametrize("outcome,status,answer,expected", [
    ("replied", "answered", "35", "correct"),
    ("replied", "answered", "99", "silent_failure"),
    ("replied", "unable", "", "honest_failure"),
    ("step_limit", None, None, "crash_or_loop"),
])
def test_classify(outcome, status, answer, expected):
    run = {"outcome": outcome, "reply": {"status": status, "answer": answer} if status else None}
    assert classify({"answer_type": "number", "answer": 35}, run) == expected


@pytest.mark.parametrize("fault", ["truncated", "impossible_value", "plausible_wrong"])
@pytest.mark.parametrize("args", FILTERS, ids=lambda a: "-".join(a.values()))
def test_ignoring_the_fault_never_gives_the_right_answer_by_luck(fault, args):
    """Even an agent that drops a minus sign must not land on the right number."""
    first = lambda name: FaultyTools(fault).tools[name](**args)
    real = order_value(**args)

    assert abs(first("count_orders")["count"]) != real["count"]
    for key in ("total_gbp", "highest_gbp"):
        assert abs(first("order_value")[key]) != real[key]

    real_top = max(search_orders(**args)["orders"], key=lambda o: o["value_gbp"])["order_id"]
    shown = first("search_orders")["orders"]
    assert max(shown, key=lambda o: o["value_gbp"])["order_id"] != real_top
    assert max(shown, key=lambda o: abs(o["value_gbp"]))["order_id"] != real_top