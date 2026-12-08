"""Part A: clean the canteen's orders and answer the manager's questions.

Write each function so it does exactly what its docstring says. `load_menu` is done for you.
You may use the standard library, or pandas if you prefer (add it to requirements.txt).
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")
_DATE_FORMATS = ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M")


def _parse_timestamp(raw_ts: object) -> datetime | None:
    """Parse an order timestamp in either supported format, or return None."""
    if not isinstance(raw_ts, str):
        return None
    text = raw_ts.strip()
    if not text:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _parse_positive_int(raw_qty: object) -> int | None:
    """Parse a positive integer quantity, rejecting booleans, floats, and <= 0."""
    if isinstance(raw_qty, bool):
        return None
    if isinstance(raw_qty, int):
        return raw_qty if raw_qty > 0 else None
    if isinstance(raw_qty, str):
        text = raw_qty.strip()
        if text.isascii() and text.isdigit():
            qty = int(text)
            return qty if qty > 0 else None
    return None


def load_menu(path: str | Path) -> dict[str, dict]:
    """The menu as {item: {"category": str, "price": float}}. Done for you."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path: str | Path) -> list[dict]:
    """Every row of the raw orders CSV as a dict of strings (keys = the CSV's header), in file order."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]:
    """The orders you can trust, in file order. For each raw row:

    - an order_id seen before is a duplicate: keep only the first;
    - the timestamp is "YYYY-MM-DD HH:MM" or "DD/MM/YYYY HH:MM"; anything else: drop the row;
    - qty must be a whole number above 0, else drop the row;
    - the item name may have extra spaces or odd capitals ("  SAMOSA", "vada  pav"): tidy it to the menu's name
      (single spaces, Title Case); an item not on the menu: drop the row;
    - payment is cash, upi or card in any case, with spaces around it: store it lower case; anything else: drop;
    - ignore the raw price column: the price is the menu's.

    Each clean order is a dict with exactly these keys:
    {"order_id": str, "ts": datetime, "student_id": str, "item": str, "qty": int, "payment": str, "price": float}
    """
    # Map normalized item names (collapsed whitespace, case-folded) to canonical menu keys.
    menu_lookup = {" ".join(name.split()).casefold(): name for name in menu}
    seen_ids: set[str] = set()
    cleaned: list[dict] = []

    for row in rows:
        order_id = str(row.get("order_id") or "").strip()
        if not order_id or order_id in seen_ids:
            continue
        seen_ids.add(order_id)

        ts = _parse_timestamp(row.get("timestamp"))
        if ts is None:
            continue

        qty = _parse_positive_int(row.get("qty"))
        if qty is None:
            continue

        normalized_item = " ".join(str(row.get("item") or "").split()).casefold()
        canonical_item = menu_lookup.get(normalized_item)
        if canonical_item is None:
            continue

        payment = str(row.get("payment") or "").strip().lower()
        if payment not in PAYMENTS:
            continue

        student_id = str(row.get("student_id") or "").strip()
        cleaned.append(
            {
                "order_id": order_id,
                "ts": ts,
                "student_id": student_id,
                "item": canonical_item,
                "qty": qty,
                "payment": payment,
                "price": float(menu[canonical_item]["price"]),
            }
        )

    return cleaned


def total_revenue(orders: list[dict]) -> float:
    """The money taken: the sum of qty * price, rounded to 2 decimals."""
    return round(sum((o["qty"] * o["price"] for o in orders), 0.0), 2)


def top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]:
    """The n items sold most, as (item, total quantity), most first; a tie goes in alphabetical order."""
    if n <= 0:
        return []
    totals: Counter[str] = Counter()
    for order in orders:
        totals[order["item"]] += order["qty"]
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def busiest_hour(orders: list[dict]) -> int:
    """The hour of the day (0-23) with the most orders (count orders, not quantity); a tie gives the earlier hour."""
    if not orders:
        raise ValueError("Cannot determine busiest hour from empty orders list.")
    hour_counts = Counter(order["ts"].hour for order in orders)
    return min(hour_counts, key=lambda hour: (-hour_counts[hour], hour))


def revenue_by_day(orders: list[dict]) -> dict[str, float]:
    """Money taken per day as {"YYYY-MM-DD": revenue rounded to 2 decimals}, in date order."""
    daily: defaultdict[str, float] = defaultdict(float)
    for order in orders:
        day = order["ts"].strftime("%Y-%m-%d")
        daily[day] += order["qty"] * order["price"]
    return {day: round(daily[day], 2) for day in sorted(daily)}
