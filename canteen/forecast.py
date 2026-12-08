"""Part D: forecast how much of each item the canteen will sell, and turn it into a cooking plan."""
from __future__ import annotations

from datetime import datetime, timedelta


def forecast(orders: list[dict], days: int = 7) -> dict[str, dict[str, int]]:
    if not orders:
        return {}

    last_d = orders[0]["ts"].date()
    all_items = []
    for o in orders:
        if o["ts"].date() > last_d:
            last_d = o["ts"].date()
        if o["item"] not in all_items:
            all_items.append(o["item"])

    # Just repeat the last recorded day's sales for every upcoming day
    last_counts = {}
    for it in all_items:
        last_counts[it] = 0
    for o in orders:
        if o["ts"].date() == last_d:
            last_counts[o["item"]] = last_counts[o["item"]] + o["qty"]

    res = {}
    for k in range(1, days + 1):
        d_str = (last_d + timedelta(days=k)).strftime("%Y-%m-%d")
        res[d_str] = dict(last_counts)
    return res


def cooking_plan(fc: dict[str, dict[str, int]]) -> list[str]:
    if len(fc) == 0:
        return []
    dates = list(fc.keys())
    items = []
    for d in dates:
        for it in fc[d]:
            if it not in items:
                items.append(it)
    items.sort()

    lines = []
    for it in items:
        tot = 0
        best_d = dates[0]
        best_q = -1
        for d in dates:
            q = fc[d].get(it, 0)
            tot = tot + q
            if q >= best_q:
                best_q = q
                best_d = d
        day_name = datetime.strptime(best_d, "%Y-%m-%d").strftime("%a")
        s = it + ": cook " + str(tot) + " over the next " + str(len(dates)) + " days, max on " + day_name + " " + best_d
        lines.append(s)
    return lines


def mae(fc: dict[str, dict[str, int]], actual: dict[str, dict[str, int]]) -> float:
    """Mean absolute error: the average of |forecast - actual| over every (date, item) in `actual`. Done for you.

    A date or item missing from `fc` counts as a forecast of 0. Lower is better.
    """
    errors = [abs(fc.get(d, {}).get(i, 0) - q) for d in actual for i, q in actual[d].items()]
    return sum(errors) / len(errors)
