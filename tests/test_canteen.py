"""Additional unit and integration tests for Parts A, B, and D."""
from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from canteen.analysis import (
    busiest_hour,
    clean,
    load_menu,
    load_orders,
    revenue_by_day,
    top_items,
    total_revenue,
)
from canteen.forecast import cooking_plan, forecast, mae
from sql.load_db import build
from sql.run_queries import read_queries

SAMPLE_MENU = {
    "Samosa": {"category": "Snacks", "price": 15.0},
    "Vada Pav": {"category": "Snacks", "price": 20.0},
    "Masala Chai": {"category": "Drinks", "price": 12.0},
    "Lassi": {"category": "Drinks", "price": 35.0},
    "Gulab Jamun": {"category": "Desserts", "price": 25.0},
}


def make_raw_row(
    order_id: str,
    timestamp: str,
    item: str,
    qty: object = "1",
    payment: str = "UPI",
    student_id: str = "S001",
    price: str = "₹999",
) -> dict:
    return {
        "order_id": order_id,
        "timestamp": timestamp,
        "student_id": student_id,
        "item": item,
        "qty": qty,
        "price": price,
        "payment": payment,
        "feedback": "",
    }


# ---------------------------------------------------------------------------
# Part A: Data Cleaning & Summary Metrics
# ---------------------------------------------------------------------------


def test_load_orders_and_menu_preserves_order(tmp_path: Path):
    menu_csv = tmp_path / "menu.csv"
    menu_csv.write_text("item,category,price\nSamosa,Snacks,15\n", encoding="utf-8")

    orders_csv = tmp_path / "orders.csv"
    with orders_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["order_id", "timestamp", "student_id", "item", "qty", "price", "payment", "feedback"],
        )
        writer.writeheader()
        writer.writerow(make_raw_row("ORD01", "2026-08-01 09:00", "Samosa"))
        writer.writerow(make_raw_row("ORD02", "01/08/2026 10:00", "Samosa", qty="2"))

    menu = load_menu(menu_csv)
    rows = load_orders(orders_csv)
    assert menu == {"Samosa": {"category": "Snacks", "price": 15.0}}
    assert [r["order_id"] for r in rows] == ["ORD01", "ORD02"]
    assert rows[1]["qty"] == "2"


def test_clean_keeps_distinct_similar_orders_and_drops_duplicate_ids():
    rows = [
        make_raw_row("ORD1", "2026-08-14 12:05", "Samosa", qty="1", payment="UPI", student_id="S001"),
        # Exact duplicate order_id -> dropped
        make_raw_row("ORD1", "2026-08-14 12:05", "Samosa", qty="1", payment="UPI", student_id="S001"),
        # Different order_id with identical details -> MUST be kept
        make_raw_row("ORD2", "2026-08-14 12:05", "Samosa", qty="1", payment="UPI", student_id="S001"),
    ]
    cleaned = clean(rows, SAMPLE_MENU)
    assert [o["order_id"] for o in cleaned] == ["ORD1", "ORD2"]


def test_clean_rejects_malformed_dates_quantities_items_and_payments():
    rows = [
        make_raw_row("", "2026-08-14 12:05", "Samosa"),
        make_raw_row("ORD1", "", "Samosa"),
        make_raw_row("ORD2", "32/13/2026 25:61", "Samosa"),
        make_raw_row("ORD3", "2026/08/14 12:05", "Samosa"),
        make_raw_row("ORD4", "2026-08-14 12:05", "Samosa", qty="0"),
        make_raw_row("ORD5", "2026-08-14 12:05", "Samosa", qty="-3"),
        make_raw_row("ORD6", "2026-08-14 12:05", "Samosa", qty="1.5"),
        make_raw_row("ORD7", "2026-08-14 12:05", "Samosa", qty="abc"),
        make_raw_row("ORD8", "2026-08-14 12:05", "Samosa", qty=True),
        make_raw_row("ORD9", "2026-08-14 12:05", "Momos"),
        make_raw_row("ORD10", "2026-08-14 12:05", "Samosa", payment="crypto"),
        make_raw_row("ORD11", "14/08/2026 09:30", "  vada   PAV ", qty=" 2 ", payment="  CaSh "),
    ]
    cleaned = clean(rows, SAMPLE_MENU)
    assert len(cleaned) == 1
    assert cleaned[0] == {
        "order_id": "ORD11",
        "ts": datetime(2026, 8, 14, 9, 30),
        "student_id": "S001",
        "item": "Vada Pav",
        "qty": 2,
        "payment": "cash",
        "price": 20.0,
    }


def test_metrics_on_empty_and_tied_datasets():
    assert clean([], SAMPLE_MENU) == []
    assert total_revenue([]) == 0.0
    assert top_items([], 3) == []
    assert revenue_by_day([]) == {}
    with pytest.raises(ValueError):
        busiest_hour([])

    orders = clean(
        [
            # Hour 9 has 2 orders (total qty 2), hour 12 has 1 order (qty 10) -> busiest hour is 9!
            make_raw_row("O1", "2026-08-15 12:00", "Samosa", qty="10"),
            make_raw_row("O2", "2026-08-14 09:05", "Lassi", qty="1"),
            make_raw_row("O3", "2026-08-14 09:15", "Samosa", qty="1"),
            make_raw_row("O4", "2026-08-14 10:00", "Lassi", qty="10"),
            make_raw_row("O5", "2026-08-14 10:30", "Masala Chai", qty="5"),
        ],
        SAMPLE_MENU,
    )
    # Samosa=11, Lassi=11 (tie -> Lassi comes before Samosa alphabetically)
    assert top_items(orders, 2) == [("Lassi", 11), ("Samosa", 11)]
    assert top_items(orders, 0) == []
    # Hour 9 has 2 orders, Hour 10 has 2 orders (tie -> earlier hour 9 wins)
    assert busiest_hour(orders) == 9
    # Revenue by day sorted chronologically
    assert list(revenue_by_day(orders).items()) == [
        ("2026-08-14", 460.0),  # 35 + 15 + 350 + 60
        ("2026-08-15", 150.0),  # 10 * 15
    ]
    assert total_revenue(orders) == 610.0


# ---------------------------------------------------------------------------
# Part B: SQL Analysis
# ---------------------------------------------------------------------------


def test_sql_queries_with_ties_unused_items_and_percentages(tmp_path: Path):
    orders = clean(
        [
            # 2026-08-01: Samosa qty=3 (45), Vada Pav qty=3 (60) -> tie on day 1, Samosa wins alphabetically
            make_raw_row("O1", "2026-08-01 09:00", "Samosa", qty="3", payment="upi", student_id="S002"),
            make_raw_row("O2", "2026-08-01 10:00", "Vada Pav", qty="3", payment="cash", student_id="S001"),
            # 2026-08-02: Lassi qty=2 (70)
            make_raw_row("O3", "2026-08-02 11:00", "Lassi", qty="2", payment="upi", student_id="S003"),
            make_raw_row("O4", "2026-08-02 12:00", "Masala Chai", qty="1", payment="card", student_id="S004"),
            make_raw_row("O5", "2026-08-02 13:00", "Samosa", qty="1", payment="cash", student_id="S005"),
            make_raw_row("O6", "2026-08-02 14:00", "Samosa", qty="1", payment="card", student_id="S006"),
        ],
        SAMPLE_MENU,
    )
    # Spend per student: S003=70, S001=60, S002=45, S005=15, S006=15, S004=12
    # S005 & S006 tie at 15.0 -> S005 comes first, S004 is 6th and excluded by LIMIT 5.
    db_path = build(tmp_path / "test.db", SAMPLE_MENU, orders)
    queries = read_queries()
    assert set(queries) == {1, 2, 3, 4, 5}

    con = sqlite3.connect(db_path)
    try:
        q1 = con.execute(queries[1]).fetchall()
        assert q1 == [("Snacks", 135.0), ("Drinks", 82.0), ("Desserts", 0.0)]

        q2 = con.execute(queries[2]).fetchall()
        assert q2 == [("S003", 70.0), ("S001", 60.0), ("S002", 45.0), ("S005", 15.0), ("S006", 15.0)]

        q3 = con.execute(queries[3]).fetchall()
        assert q3 == [("Gulab Jamun",)]

        q4 = con.execute(queries[4]).fetchall()
        assert q4 == [("2026-08-01", "Samosa", 3), ("2026-08-02", "Lassi", 2)]

        # Payment counts out of 6: card=2 (33.3), cash=2 (33.3), upi=2 (33.3) -> alphabetical tie break
        q5 = con.execute(queries[5]).fetchall()
        assert q5 == [("card", 33.3), ("cash", 33.3), ("upi", 33.3)]
    finally:
        con.close()


def test_sql_queries_on_empty_orders(tmp_path: Path):
    db_path = build(tmp_path / "empty.db", SAMPLE_MENU, [])
    queries = read_queries()
    con = sqlite3.connect(db_path)
    try:
        assert con.execute(queries[1]).fetchall() == [("Desserts", 0.0), ("Drinks", 0.0), ("Snacks", 0.0)]
        assert con.execute(queries[2]).fetchall() == []
        assert con.execute(queries[3]).fetchall() == [
            ("Gulab Jamun",),
            ("Lassi",),
            ("Masala Chai",),
            ("Samosa",),
            ("Vada Pav",),
        ]
        assert con.execute(queries[4]).fetchall() == []
        assert con.execute(queries[5]).fetchall() == []
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Part D: Forecasting & Cooking Plan
# ---------------------------------------------------------------------------


def test_forecast_counts_missing_intermediate_days_as_zero():
    # Day 0: 7 Samosas, Days 1..6: NO orders (0 sold), Day 7: 7 Samosas -> average is 14/8 = 1.75/day, NOT 7/day!
    start = datetime(2026, 8, 3, 12, 0)  # Monday
    orders = [
        {"order_id": "O1", "ts": start, "student_id": "S001", "item": "Samosa", "qty": 7, "payment": "upi", "price": 15.0},
        {
            "order_id": "O2",
            "ts": start + timedelta(days=7),
            "student_id": "S001",
            "item": "Samosa",
            "qty": 7,
            "payment": "upi",
            "price": 15.0,
        },
    ]
    fc = forecast(orders, days=7)
    assert list(fc) == [f"2026-08-{d}" for d in range(11, 18)]
    total_predicted = sum(day["Samosa"] for day in fc.values())
    # Must reflect the 6 empty days (well below 49, which ignoring zeros would produce)
    assert 0 <= total_predicted <= 20


def test_forecast_handles_limited_history_and_sparse_items():
    # Only 1 order on a single day
    single_order = [
        {
            "order_id": "O1",
            "ts": datetime(2026, 8, 10, 12, 0),
            "student_id": "S001",
            "item": "Lassi",
            "qty": 3,
            "payment": "cash",
            "price": 35.0,
        }
    ]
    fc = forecast(single_order, days=7)
    assert len(fc) == 7
    assert list(fc)[0] == "2026-08-11"
    assert all(day == {"Lassi": 3} for day in fc.values())

    # Sparse item appearing once in 14 days must still appear on every forecasted date
    start = datetime(2026, 8, 3, 12, 0)
    orders = [
        {
            "order_id": f"S{k}",
            "ts": start + timedelta(days=k),
            "student_id": "S001",
            "item": "Samosa",
            "qty": 4,
            "payment": "upi",
            "price": 15.0,
        }
        for k in range(14)
    ]
    orders.append(
        {
            "order_id": "K1",
            "ts": start + timedelta(days=3),
            "student_id": "S002",
            "item": "Kulfi",
            "qty": 2,
            "payment": "upi",
            "price": 30.0,
        }
    )
    fc_sparse = forecast(orders, days=7)
    assert all(set(day) == {"Kulfi", "Samosa"} for day in fc_sparse.values())
    assert all(isinstance(q, int) and q >= 0 for day in fc_sparse.values() for q in day.values())


def test_forecast_no_future_leakage_and_edge_cases():
    with pytest.raises(ValueError):
        forecast([], days=7)

    start = datetime(2026, 8, 3, 12, 0)
    base_orders = [
        {
            "order_id": f"O{k}",
            "ts": start + timedelta(days=k),
            "student_id": "S001",
            "item": "Samosa",
            "qty": 5 + (k % 3),
            "payment": "upi",
            "price": 15.0,
        }
        for k in range(21)
    ]
    assert forecast(base_orders, days=0) == {}

    fc_before = forecast(base_orders, days=7)
    # Appending future orders and filtering back before cutoff must yield identical forecast
    future_orders = base_orders + [
        {
            "order_id": "FUT1",
            "ts": start + timedelta(days=25),
            "student_id": "S001",
            "item": "Samosa",
            "qty": 999,
            "payment": "upi",
            "price": 15.0,
        }
    ]
    cutoff = (start + timedelta(days=21)).date()
    fc_filtered = forecast([o for o in future_orders if o["ts"].date() < cutoff], days=7)
    assert fc_before == fc_filtered


def test_cooking_plan_tie_breaking_and_empty():
    assert cooking_plan({}) == []
    fc = {
        "2026-08-24": {"Samosa": 10, "Lassi": 5},
        "2026-08-25": {"Samosa": 10, "Lassi": 2},
    }
    lines = cooking_plan(fc)
    assert lines == [
        "Lassi: cook 7 over the next 2 days, most on Mon 2026-08-24 (5)",
        "Samosa: cook 20 over the next 2 days, most on Mon 2026-08-24 (10)",
    ]


def test_mae_helper_behavior():
    fc = {"2026-08-24": {"Samosa": 10}}
    actual = {"2026-08-24": {"Samosa": 8, "Lassi": 2}}
    # |10 - 8| = 2, |0 - 2| = 2 -> avg = 2.0
    assert mae(fc, actual) == 2.0


# ---------------------------------------------------------------------------
# Part C (Stretch): FastAPI Endpoints
# ---------------------------------------------------------------------------


def test_api_summary_and_item_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient
    import api.app as app_module

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "menu.csv").write_text(
        "item,category,price\nSamosa,Snacks,15\nMasala Chai,Drinks,12\nRasmalai,Desserts,45\n",
        encoding="utf-8",
    )
    (data_dir / "orders.csv").write_text(
        "order_id,timestamp,student_id,item,qty,price,payment,feedback\n"
        "O1,2026-08-14 12:00,S001,samosa,2,₹99,upi,\n"
        "O2,2026-08-14 12:30,S002,Masala Chai,1,12,cash,\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(app_module, "ROOT", tmp_path)

    client = TestClient(app_module.app)

    res_summary = client.get("/summary")
    assert res_summary.status_code == 200
    assert res_summary.json() == {
        "total_revenue": 42.0,
        "busiest_hour": 12,
        "top_items": [{"item": "Samosa", "qty": 2}, {"item": "Masala Chai", "qty": 1}],
    }

    res_item = client.get("/items/MASALA  CHAI")
    assert res_item.status_code == 200
    assert res_item.json() == {"item": "Masala Chai", "qty": 1, "revenue": 12.0}

    res_zero = client.get("/items/rasmalai")
    assert res_zero.status_code == 200
    assert res_zero.json() == {"item": "Rasmalai", "qty": 0, "revenue": 0.0}

    res_missing = client.get("/items/pizza")
    assert res_missing.status_code == 404
