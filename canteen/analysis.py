import csv
from datetime import datetime
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")


def load_menu(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path):
    f = open(path, newline="", encoding="utf-8")
    data = list(csv.DictReader(f))
    f.close()
    return data


def clean(rows, menu):
    m_map = {}
    for k in menu:
        m_map[" ".join(k.split()).lower()] = k

    seen = set()
    out = []
    for r in rows:
        oid = str(r.get("order_id") or "").strip()
        if oid == "" or oid in seen:
            continue
        seen.add(oid)

        raw_ts = r.get("timestamp")
        if type(raw_ts) is not str:
            continue
        raw_ts = raw_ts.strip()
        if not raw_ts:
            continue
        dt = None
        for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"):
            try:
                dt = datetime.strptime(raw_ts, fmt)
                break
            except ValueError:
                pass
        if dt is None:
            continue

        raw_q = r.get("qty")
        q = None
        if type(raw_q) is bool:
            continue
        elif type(raw_q) is int:
            if raw_q > 0:
                q = raw_q
        elif type(raw_q) is str:
            s = raw_q.strip()
            if s.isascii() and s.isdigit():
                if int(s) > 0:
                    q = int(s)
        if q is None:
            continue

        nm = " ".join(str(r.get("item") or "").split()).lower()
        if nm not in m_map:
            continue
        real_item = m_map[nm]

        pay = str(r.get("payment") or "").strip().lower()
        if pay not in PAYMENTS:
            continue

        out.append({
            "order_id": oid,
            "ts": dt,
            "student_id": str(r.get("student_id") or "").strip(),
            "item": real_item,
            "qty": q,
            "payment": pay,
            "price": float(menu[real_item]["price"]),
        })
    return out


def total_revenue(orders):
    tot = 0.0
    for x in orders:
        tot = tot + x["qty"] * x["price"]
    return round(tot, 2)


def top_items(orders, n=3):
    if n <= 0:
        return []
    c = {}
    for x in orders:
        it = x["item"]
        if it not in c:
            c[it] = 0
        c[it] += x["qty"]
    arr = list(c.items())
    arr.sort(key=lambda z: (-z[1], z[0]))
    return arr[:n]


def busiest_hour(orders):
    if len(orders) == 0:
        raise ValueError("empty")
    h = {}
    for x in orders:
        hr = x["ts"].hour
        if hr not in h:
            h[hr] = 0
        h[hr] += 1
    best_h = None
    best_c = -1
    for hr in sorted(h.keys()):
        if h[hr] > best_c:
            best_c = h[hr]
            best_h = hr
    return best_h


def revenue_by_day(orders):
    d = {}
    for x in orders:
        k = x["ts"].strftime("%Y-%m-%d")
        if k not in d:
            d[k] = 0.0
        d[k] += x["qty"] * x["price"]
    res = {}
    for k in sorted(d.keys()):
        res[k] = round(d[k], 2)
    return res
