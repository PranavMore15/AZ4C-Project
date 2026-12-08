"""Part D: forecast how much of each item the canteen will sell, and turn it into a cooking plan.

Write `forecast` and `cooking_plan` so they do exactly what their docstrings say. `mae` is done for you: use it in
RESEARCH.md to compare your methods on a held-back last week of your own data.
You may use the standard library, numpy or pandas (add what you use to requirements.txt).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta


def _build_daily_totals(orders: list[dict]) -> tuple[list[date], list[str], dict[date, dict[str, int]]]:
    """Build a gap-free daily quantity table from first to last order date."""
    order_dates = [o["ts"].date() for o in orders]
    start_day, end_day = min(order_dates), max(order_dates)
    num_days = (end_day - start_day).days + 1
    all_days = [start_day + timedelta(days=offset) for offset in range(num_days)]

    items = sorted({o["item"] for o in orders})
    daily_counts: dict[date, dict[str, int]] = {day: {item: 0 for item in items} for day in all_days}
    for order in orders:
        daily_counts[order["ts"].date()][order["item"]] += order["qty"]

    return all_days, items, daily_counts


def _weekday_factors(all_days: list[date], daily_counts: dict[date, dict[str, int]]) -> dict[int, float]:
    """Compute normalized weekday multipliers (mean = 1.0 across observed weekdays)."""
    weekday_totals: dict[int, list[int]] = defaultdict(list)
    for day in all_days:
        weekday_totals[day.weekday()].append(sum(daily_counts[day].values()))

    weekday_means = {wd: sum(vals) / len(vals) for wd, vals in weekday_totals.items()}
    avg_weekday_mean = sum(weekday_means.values()) / len(weekday_means) if weekday_means else 0.0

    if avg_weekday_mean <= 0:
        return {wd: 1.0 for wd in range(7)}

    return {
        wd: (weekday_means[wd] / avg_weekday_mean) if wd in weekday_means else 1.0
        for wd in range(7)
    }


def forecast(orders: list[dict], days: int = 7) -> dict[str, dict[str, int]]:
    """Predict how many of each item will be sold on each of the `days` days after the last order date.

    `orders` are clean orders (what Part A's clean() returns). Return
    {"YYYY-MM-DD": {item: quantity, ...}, ...} with:

    - exactly `days` dates: the day after the last order date, the day after that, and so on, in date order;
    - every item that appears in `orders`, on every date;
    - each quantity a whole number (int), 0 or more.

    A day between the first and last order date with no orders counts as 0 sold.
    """
    if days <= 0:
        return {}
    if not orders:
        raise ValueError("Cannot generate a forecast from an empty orders list.")

    all_days, items, daily_counts = _build_daily_totals(orders)
    last_day = all_days[-1]
    factors = _weekday_factors(all_days, daily_counts)

    # Use a 21-day (3 full weeks) moving window when available to capture recent demand level.
    window = min(21, len(all_days))
    recent_days = all_days[-window:]

    # If the recent window does not cover full 7-day cycles, deseasonalize before averaging.
    if len(recent_days) % 7 == 0:
        item_base_level = {
            item: sum(daily_counts[day][item] for day in recent_days) / len(recent_days)
            for item in items
        }
    else:
        item_base_level = {}
        for item in items:
            deseasoned = [
                (daily_counts[day][item] / factors[day.weekday()])
                if factors[day.weekday()] > 0
                else float(daily_counts[day][item])
                for day in recent_days
            ]
            item_base_level[item] = sum(deseasoned) / len(deseasoned)

    predictions: dict[str, dict[str, int]] = {}
    for step in range(1, days + 1):
        target_day = last_day + timedelta(days=step)
        factor = factors[target_day.weekday()]
        predictions[target_day.isoformat()] = {
            item: max(0, round(item_base_level[item] * factor))
            for item in items
        }

    return predictions


def cooking_plan(fc: dict[str, dict[str, int]]) -> list[str]:
    """One line per item for the cook, items in alphabetical order.

    `fc` is what forecast() returns. Each line starts with "<item>: cook <total> over the next <n> days", where
    <total> is the sum of that item's forecast and <n> is the number of dates in `fc`. After that, add anything that
    helps the cook, for example the busiest day:
    "Samosa: cook 84 over the next 7 days, most on Wed 2026-09-16 (16)"
    """
    if not fc:
        return []

    dates = sorted(fc)
    n_days = len(dates)
    items = sorted({item for day_counts in fc.values() for item in day_counts})

    lines: list[str] = []
    for item in items:
        total = sum(fc[day].get(item, 0) for day in dates)
        # Break ties in favor of the earliest date in the forecast horizon.
        busiest_day = max(dates, key=lambda day: (fc[day].get(item, 0), -dates.index(day)))
        busiest_qty = fc[busiest_day].get(item, 0)
        day_abbr = datetime.strptime(busiest_day, "%Y-%m-%d").strftime("%a")
        lines.append(
            f"{item}: cook {total} over the next {n_days} days, most on {day_abbr} {busiest_day} ({busiest_qty})"
        )

    return lines


def mae(fc: dict[str, dict[str, int]], actual: dict[str, dict[str, int]]) -> float:
    """Mean absolute error: the average of |forecast - actual| over every (date, item) in `actual`. Done for you.

    A date or item missing from `fc` counts as a forecast of 0. Lower is better.
    """
    errors = [abs(fc.get(d, {}).get(i, 0) - q) for d in actual for i, q in actual[d].items()]
    return sum(errors) / len(errors)
