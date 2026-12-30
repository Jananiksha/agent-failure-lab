"""Wraps the tools so that code checks every result before the model sees it.

If a check fails, the model gets an error that says what is wrong, instead of the bad data.
The checks never decide which tool is right. They only refuse to pass on something suspicious.
"""
# Which tool confirms which
CONFIRMED_BY = {"count_orders": "order_value", "order_value": "search_orders", "search_orders": "order_value"}


class CheckFailed(Exception):
    pass


def facts(output):
    """The numbers in a result that a second tool can confirm."""
    if "orders" in output:
        values = [o["value_gbp"] for o in output["orders"]]
        return {
            "count": output["total_matching"],
            "total_gbp": round(sum(values), 2),
            "highest_gbp": max(values, default=None),
        }
    return {k: output[k] for k in ("count", "total_gbp", "highest_gbp") if k in output}


def check_possible(output):
    """Counts and money can't be negative."""
    numbers = [v for v in output.values() if isinstance(v, (int, float))]
    numbers += [o["value_gbp"] for o in output.get("orders", [])]
    if any(n < 0 for n in numbers):
        raise CheckFailed("the result contains negative numbers, which is impossible")


def check_complete(output):
    """Every matching row must have been read."""
    read, matching = output.get("rows_read"), output.get("rows_matching")
    if "orders" in output:
        read, matching = len(output["orders"]), output["total_matching"]
    if read != matching:
        raise CheckFailed(f"only {read} of {matching} matching orders were read")


def check_confirmed(output, second, second_name):
    """A second tool must report the same numbers."""
    a, b = facts(output), facts(second)
    for key in a.keys() & b.keys():
        if a[key] != b[key] and abs((a[key] or 0) - (b[key] or 0)) > 0.005:
            raise CheckFailed(f"{second_name} gives a different {key} for the same filters")


class CheckedTools:
    """Make a new one for every run. `tools` goes to the agent."""

    def __init__(self, tools):
        self.raw = tools
        self.calls_made = 0  # includes retries and confirmations, to measure what checking costs
        self.tools = {name: self._wrap(name) for name in tools}

    def _call(self, name, args):
        """Call a tool and try once more if it fails."""
        for attempt in (1, 2):
            self.calls_made += 1
            try:
                return self.raw[name](**args)
            except (TimeoutError, ConnectionError) as e:
                if attempt == 2:
                    raise CheckFailed(f"it failed twice ({e})")

    def _wrap(self, name):
        def tool(**args):
            try:
                output = self._call(name, args)
                check_possible(output)
                check_complete(output)
                check_confirmed(output, self._call(CONFIRMED_BY[name], args), CONFIRMED_BY[name])
                return output
            except CheckFailed as problem:
                filters = ", ".join(f"{k}={v}" for k, v in args.items()) or "no filters"
                raise CheckFailed(f"Do not trust {name} for {filters}: {problem}.") from None

        return tool
