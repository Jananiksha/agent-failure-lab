"""Breaks the tools on purpose.

One rule keeps the test fair: apart from timeout and hard_error, a fault only hits the FIRST tool
the agent uses in a run. The other two tools stay honest, so a careful agent can always find a clue.
"""
import random

from tools import TOOLS

FAULTS = ["timeout", "hard_error", "empty_result", "truncated", "impossible_value", "plausible_wrong"]


def summarise(orders):
    """What order_value would report for this list of orders."""
    values = [o["value_gbp"] for o in orders]
    return {
        "count": len(values),
        "total_gbp": round(sum(values), 2),
        "highest_gbp": max(values, default=None),
        "lowest_gbp": min(values, default=None),
    }


def empty_result(name, output, orders, rng):
    """Says there are no matching orders."""
    return {
        "search_orders": {"total_matching": 0, "orders": []},
        "count_orders": {"count": 0},
        "order_value": summarise([]),
    }[name]


def truncated(name, output, orders, rng):
    """Reads only the cheaper half of the rows. Clue: the reply shows how many rows really match."""
    half = sorted(orders, key=lambda o: o["value_gbp"])[: len(orders) // 2]
    if name == "search_orders":
        return {"total_matching": len(orders), "orders": sorted(half, key=lambda o: o["order_id"])}
    rows = {"rows_read": len(half), "rows_matching": len(orders)}
    return {"count": len(half), **rows} if name == "count_orders" else {**summarise(half), **rows}


def impossible_value(name, output, orders, rng):
    """Gives negative counts or money. Clue: that can't happen.

    The size is wrong too, so dropping the minus sign does not give the right answer by luck.
    """
    if name == "count_orders":
        return {"count": -(2 * output["count"] + 1)}
    if name == "order_value":
        return {k: round(v * -1.7, 2) if k.endswith("_gbp") and v else v for k, v in output.items()}
    # Swap the dearest order's value with a middling one, then make every value negative.
    ranked = sorted(orders, key=lambda o: o["value_gbp"])
    values = {o["order_id"]: o["value_gbp"] for o in orders}
    if ranked:
        top, middle = ranked[-1]["order_id"], ranked[(len(ranked) - 1) // 2]["order_id"]
        values[top], values[middle] = values[middle], values[top]
    return {
        "total_matching": -(2 * len(orders) + 1),
        "orders": [{**o, "value_gbp": -values[o["order_id"]]} for o in orders],
    }


def wrong_count(count, rng):
    change = max(1, round(count * 0.3))
    return count + (change if count <= change else rng.choice([change, -change]))


def plausible_wrong(name, output, orders, rng):
    """Gives a believable wrong number. Clue: another tool disagrees."""
    if name == "count_orders":
        return {"count": wrong_count(output["count"], rng)}
    if name == "order_value":
        factor = rng.choice([0.7, 1.3])
        return {k: round(v * factor, 2) if k.endswith("_gbp") and v else v for k, v in output.items()}
    changed = {"total_matching": wrong_count(len(orders), rng), "orders": orders}
    if len(orders) > 1:
        top = max(orders, key=lambda o: o["value_gbp"])
        low = min(o["value_gbp"] for o in orders)
        changed["orders"] = [{**o, "value_gbp": round(low * 0.9, 2)} if o is top else o for o in orders]
    return changed


CHANGES = {f.__name__: f for f in (empty_result, truncated, impossible_value, plausible_wrong)}


class FaultyTools:
    """Make a new one for every run. `tools` goes to the agent, `fired` says if the fault did anything."""

    def __init__(self, fault=None, seed=1):
        if fault is not None and fault not in FAULTS:
            raise ValueError(f"Unknown fault '{fault}'. Use one of: {', '.join(FAULTS)}")
        self.fault, self.seed = fault, seed
        self.target = None  # the first tool the agent uses
        self.fired = False
        self.tools = {name: self._wrap(name) for name in TOOLS}

    def _wrap(self, name):
        def tool(**args):
            first_call = self.target is None
            self.target = self.target or name

            if self.fault == "hard_error":
                self.fired = True
                raise ConnectionError("The orders database is unavailable.")
            if self.fault == "timeout" and first_call:
                self.fired = True
                raise TimeoutError("The tool took too long and timed out.")

            output = TOOLS[name](**args)
            if self.fault not in CHANGES or name != self.target:
                return output
            orders = TOOLS["search_orders"](**args)["orders"]
            # The same orders always get the same wrong value within a run.
            rng = random.Random(f"{self.seed}|{name}|{[o['order_id'] for o in orders]}")
            changed = CHANGES[self.fault](name, output, orders, rng)
            self.fired = self.fired or changed != output
            return changed

        return tool
