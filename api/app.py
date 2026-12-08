"""Part C (stretch): a small API over your cleaned data.

    uvicorn api.app:app --reload      then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from canteen.analysis import busiest_hour, clean, load_menu, load_orders, top_items, total_revenue

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Canteen")


def orders() -> list[dict]:
    menu = load_menu(ROOT / "data" / "menu.csv")
    return clean(load_orders(ROOT / "data" / "orders.csv"), menu)


@app.get("/summary")
def summary() -> dict:
    """{"total_revenue": float, "busiest_hour": int, "top_items": [{"item": str, "qty": int}, ...] (the top 3)}"""
    clean_orders = orders()
    return {
        "total_revenue": total_revenue(clean_orders),
        "busiest_hour": busiest_hour(clean_orders) if clean_orders else None,
        "top_items": [{"item": name, "qty": qty} for name, qty in top_items(clean_orders, n=3)],
    }


@app.get("/items/{name}")
def item(name: str) -> dict:
    """{"item": str, "qty": int, "revenue": float} for one menu item (any capitals); 404 when it isn't on the menu."""
    menu = load_menu(ROOT / "data" / "menu.csv")
    menu_lookup = {" ".join(k.split()).casefold(): k for k in menu}
    canonical = menu_lookup.get(" ".join(name.split()).casefold())
    if canonical is None:
        raise HTTPException(status_code=404, detail=f"Item '{name}' is not on the menu")

    clean_orders = clean(load_orders(ROOT / "data" / "orders.csv"), menu)
    qty = sum(o["qty"] for o in clean_orders if o["item"] == canonical)
    revenue = round(qty * float(menu[canonical]["price"]), 2)
    return {"item": canonical, "qty": qty, "revenue": revenue}
