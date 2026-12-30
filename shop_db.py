"""Builds shop.db: 120 made-up orders. The fixed seed gives the same data every time."""
import random
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("shop.db")

CITIES = ["Birmingham", "Bristol", "Leeds", "Manchester"]
CATEGORIES = ["books", "clothing", "electronics", "toys"]
STATUSES = ["cancelled", "delivered", "returned"]
PRICE_RANGE_PENCE = {
    "books": (500, 3000),
    "clothing": (1000, 9000),
    "electronics": (3000, 60000),
    "toys": (800, 5000),
}


def build(path=DB_PATH, seed=2027, n_orders=120):
    rng = random.Random(seed)
    rows = []
    for order_id in range(1, n_orders + 1):
        category = rng.choice(CATEGORIES)
        low, high = PRICE_RANGE_PENCE[category]
        rows.append((
            order_id,
            rng.choice(CITIES),
            category,
            rng.choices(STATUSES, weights=[15, 70, 15])[0],
            rng.randint(low, high),  # whole pence, so sums are exact
        ))

    con = sqlite3.connect(path)
    con.execute("DROP TABLE IF EXISTS orders")
    con.execute(
        "CREATE TABLE orders (order_id INTEGER PRIMARY KEY, city TEXT, "
        "category TEXT, status TEXT, value_pence INTEGER)"
    )
    con.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", rows)
    con.commit()
    con.close()


if __name__ == "__main__":
    build()
    print("Built", DB_PATH.name)
