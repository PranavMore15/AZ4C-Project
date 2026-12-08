from pathlib import Path
from fastapi import FastAPI, HTTPException
from canteen.analysis import busiest_hour, clean, load_menu, load_orders, top_items, total_revenue

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Canteen")


def orders():
    menu = load_menu(ROOT / "data" / "menu.csv")
    return clean(load_orders(ROOT / "data" / "orders.csv"), menu)


@app.get("/summary")
def summary():
    o = orders()
    top = []
    for k, v in top_items(o, 3):
        top.append({"item": k, "qty": v})
    return {
        "total_revenue": total_revenue(o),
        "busiest_hour": busiest_hour(o) if len(o) > 0 else None,
        "top_items": top,
    }


@app.get("/items/{name}")
def item(name: str):
    m = load_menu(ROOT / "data" / "menu.csv")
    found = None
    for k in m:
        if " ".join(k.split()).lower() == " ".join(name.split()).lower():
            found = k
            break
    if found is None:
        raise HTTPException(404, "not found")
    o = clean(load_orders(ROOT / "data" / "orders.csv"), m)
    q = 0
    for r in o:
        if r["item"] == found:
            q += r["qty"]
    return {"item": found, "qty": q, "revenue": round(q * float(m[found]["price"]), 2)}
