"""Part A: clean the canteen's orders and answer the manager's questions."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")


def load_menu(path: str | Path) -> dict[str, dict]:
    """The menu as {item: {"category": str, "price": float}}. Done for you."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path: str | Path) -> list[dict]:
    f = open(path, newline="", encoding="utf-8")
    data = list(csv.DictReader(f))
    f.close()
    return data


def clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]:
    res = []
    seen = []
    m_keys = {}
    for k in menu:
        m_keys[k.lower()] = k

    for r in rows:
        oid = r.get("order_id", "")
        if oid in seen:
            continue
        seen.append(oid)

        ts_str = str(r.get("timestamp", "")).strip()
        ts = None
        try:
            ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M")
        except Exception:
            try:
                ts = datetime.strptime(ts_str, "%d/%m/%Y %H:%M")
            except Exception:
                ts = None
        if ts is None:
            continue

        q_raw = r.get("qty", "")
        try:
            q = int(float(q_raw))
        except Exception:
            continue
        if q <= 0:
            continue

        it_raw = str(r.get("item", "")).strip()
        while "  " in it_raw:
            it_raw = it_raw.replace("  ", " ")
        it = m_keys.get(it_raw.lower())
        if it is None:
            continue

        p = str(r.get("payment", "")).strip().lower()
        if p == "cash":
            pay = "cash"
        elif p == "upi":
            pay = "upi"
        elif p == "card":
            pay = "card"
        else:
            continue

        res.append({
            "order_id": oid,
            "ts": ts,
            "student_id": str(r.get("student_id", "")),
            "item": it,
            "qty": q,
            "payment": pay,
            "price": float(menu[it]["price"]),
        })
    return res


def total_revenue(orders: list[dict]) -> float:
    s = 0.0
    for o in orders:
        s = s + o["qty"] * o["price"]
    return round(s, 2)


def top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]:
    d = {}
    for o in orders:
        if o["item"] in d:
            d[o["item"]] = d[o["item"]] + o["qty"]
        else:
            d[o["item"]] = o["qty"]
    arr = list(d.items())
    arr.sort(key=lambda x: x[1], reverse=True)
    return arr[:n]


def busiest_hour(orders: list[dict]) -> int:
    if len(orders) == 0:
        return 0
    h = {}
    for o in orders:
        hr = o["ts"].hour
        if hr in h:
            h[hr] += 1
        else:
            h[hr] = 1
    best_h = 0
    best_c = -1
    for k in h:
        if h[k] > best_c:
            best_c = h[k]
            best_h = k
    return best_h


def revenue_by_day(orders: list[dict]) -> dict[str, float]:
    out = {}
    for o in orders:
        day = o["ts"].strftime("%Y-%m-%d")
        if day not in out:
            out[day] = 0.0
        out[day] = round(out[day] + o["qty"] * o["price"], 2)
    return out
