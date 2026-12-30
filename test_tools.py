import itertools

import pytest

import shop_db
from tools import count_orders, order_value, search_orders


@pytest.fixture(scope="session", autouse=True)
def database():
    shop_db.build()


FILTERS = list(itertools.product(
    [""] + shop_db.CITIES, [""] + shop_db.CATEGORIES, [""] + shop_db.STATUSES
))


@pytest.mark.parametrize("city,category,status", FILTERS)
def test_tools_agree_with_each_other(city, category, status):
    found = search_orders(city, category, status)
    value = order_value(city, category, status)
    assert found["total_matching"] == len(found["orders"])
    assert count_orders(city, category, status)["count"] == found["total_matching"] == value["count"]
    assert value["total_gbp"] == pytest.approx(sum(o["value_gbp"] for o in found["orders"]))


def test_there_are_120_orders():
    assert count_orders()["count"] == 120


def test_capital_letters_do_not_matter():
    assert count_orders(city="leeds") == count_orders(city="Leeds")


def test_unknown_filter_gives_a_clear_error():
    with pytest.raises(ValueError, match="Unknown city"):
        count_orders(city="Paris")


@pytest.mark.parametrize("word", ["null", "None", "all", " any ", ""])
def test_no_filter_words_are_ignored(word):
    assert count_orders(city="Leeds", category=word, status=word) == count_orders(city="Leeds")
