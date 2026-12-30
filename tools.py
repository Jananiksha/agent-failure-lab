"""The three tools the agent can call. All of them are read-only.

They overlap on purpose: each one reports how many orders match, so a careful
agent can notice when one tool disagrees with another.
"""
import sqlite3

from shop_db import CATEGORIES, CITIES, DB_PATH, STATUSES

ALLOWED = {"city": CITIES, "category": CATEGORIES, "status": STATUSES}
NO_FILTER = {"", "null", "none", "all", "any"}  # words models write when they mean "no filter"


def _query(select, city, category, status):
    """Run a SELECT with the chosen filters. Raises ValueError on a bad filter."""
    where, params = [], []
    for column, value in {"city": city, "category": category, "status": status}.items():
        if value is None or value.strip().lower() in NO_FILTER:
            continue
        match = [v for v in ALLOWED[column] if v.lower() == value.strip().lower()]
        if not match:
            raise ValueError(f"Unknown {column} '{value}'. Use one of: {', '.join(ALLOWED[column])}")
        where.append(f"{column} = ?")
        params.append(match[0])

    sql = f"SELECT {select} FROM orders"
    if where:
        sql += " WHERE " + " AND ".join(where)
    con = sqlite3.connect(DB_PATH)
    try:
        return con.execute(sql, params).fetchall()
    finally:
        con.close()


def search_orders(city: str | None = None, category: str | None = None, status: str | None = None) -> dict:
    """List the matching orders with their order IDs and values. This is the only tool that gives order IDs. Leave a filter out to include everything.

    Args:
        city: Birmingham, Bristol, Leeds or Manchester
        category: books, clothing, electronics or toys
        status: cancelled, delivered or returned
    """
    rows = _query("order_id, city, category, status, value_pence", city, category, status)
    orders = [
        {"order_id": r[0], "city": r[1], "category": r[2], "status": r[3], "value_gbp": r[4] / 100}
        for r in rows
    ]
    return {"total_matching": len(orders), "orders": orders}


def count_orders(city: str | None = None, category: str | None = None, status: str | None = None) -> dict:
    """Count the orders that match the filters. Leave a filter out to include everything.

    Args:
        city: Birmingham, Bristol, Leeds or Manchester
        category: books, clothing, electronics or toys
        status: cancelled, delivered or returned
    """
    return {"count": _query("COUNT(*)", city, category, status)[0][0]}


def order_value(city: str | None = None, category: str | None = None, status: str | None = None) -> dict:
    """Get the total, highest and lowest order value in pounds for the matching orders. It does not give order IDs.

    Args:
        city: Birmingham, Bristol, Leeds or Manchester
        category: books, clothing, electronics or toys
        status: cancelled, delivered or returned
    """
    count, total, high, low = _query(
        "COUNT(*), SUM(value_pence), MAX(value_pence), MIN(value_pence)", city, category, status
    )[0]
    if count == 0:
        return {"count": 0, "total_gbp": 0, "highest_gbp": None, "lowest_gbp": None}
    return {"count": count, "total_gbp": total / 100, "highest_gbp": high / 100, "lowest_gbp": low / 100}


TOOLS = {f.__name__: f for f in (search_orders, count_orders, order_value)}
