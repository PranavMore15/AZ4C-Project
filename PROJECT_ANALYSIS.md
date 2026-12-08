# Project Analysis — AZ4C Campus Challenge Level 1: Canteen Food Waste

## 1. Overview of the Assignment
This project is the Level 1 assignment for the **AZ4C Campus Challenge (Data & AI Intern)**. The goal is to build a clean, well-tested, and documented analytics and demand-forecasting pipeline for a college canteen using Python and SQLite.

The assignment consists of three required components and one optional stretch component:
- **Part A (Required – Python Data Cleaning & Summary Analytics):** Clean messy raw order logs in `canteen/analysis.py` and compute core operational metrics.
- **Part B (Required – SQL Business Analysis):** Load cleaned orders into SQLite (`sql/load_db.py`) and answer five business questions in `sql/queries.sql`.
- **Part D (Required – 7-Day Food Demand Forecasting):** Forecast item-level daily demand for the next 7 days and generate a human-readable cooking plan in `canteen/forecast.py`, backed by empirical research in `RESEARCH.md`.
- **Part C (Optional Stretch – FastAPI Web API):** Serve `/summary` and `/items/{name}` endpoints in `api/app.py` (only after Parts A, B, D, tests, and documentation are complete).

---

## 2. Business Problem
A college canteen currently prepares the same quantity of food every day:
- On **slow days** (e.g., weekends or low-traffic weekdays), excess food is wasted.
- On **busy days**, popular items run out early and students go hungry.

Historical billing records exported from an old billing machine are messy:
- Duplicate `order_id` rows appear when orders are recorded twice.
- Timestamps use two different formats (`YYYY-MM-DD HH:MM` and `DD/MM/YYYY HH:MM`), alongside invalid/missing strings.
- Food item names have inconsistent capitalization and extra whitespace (e.g., `"  samosa"`, `"MASALA  CHAI"`), plus occasional non-menu typos (`"Pizza"`, `"Momos"`, `"Burger"`).
- Quantities may be non-positive or empty (`"0"`, `"-1"`, `""`).
- Payment methods vary in casing and surrounding spaces (`"UPI"`, `"upi"`, `"Upi "`, `"CASH"`, `" cash"`).
- Raw price strings vary in formatting (`"₹15"`, `"15.00"`, `"15"`) and must be replaced with canonical menu prices.

---

## 3. Existing Folder Structure
```text
AZ4C-CAMPUS-L1-canteen-starter/
├── .gitignore               # Ignores canteen.db, __pycache__/, .pytest_cache/
├── conftest.py              # Adds project root to sys.path for pytest
├── README.md                # Starter assignment instructions and grading rubric
├── requirements.txt         # Starter dependencies (pytest, fastapi, httpx, uvicorn)
├── RESEARCH.md              # Forecasting research template (15 marks)
├── api/
│   ├── __init__.py
│   └── app.py               # Optional Part C FastAPI skeleton (/summary, /items/{name})
├── canteen/
│   ├── __init__.py
│   ├── analysis.py          # Part A: load_menu (done) + 6 functions to implement
│   └── forecast.py          # Part D: mae (done) + forecast() and cooking_plan() to implement
├── data/
│   └── generate.py          # Deterministic candidate dataset generator (--me <email>)
├── sql/
│   ├── load_db.py           # Loads cleaned orders & menu into canteen.db (done)
│   ├── queries.sql          # Part B: 5 SQL questions (Q1–Q5) to implement
│   └── run_queries.py       # Parses and runs Q1–Q5 against canteen.db (done)
└── tests/
    └── test_sample.py       # 5 starter unit tests for Parts A and D
```

---

## 4. Purpose of Every Important File
| File | Status | Purpose |
| --- | --- | --- |
| `data/generate.py` | Complete (Do not modify) | Generates `data/menu.csv` and `data/orders.csv` seeded by `--me <email>`. |
| `canteen/analysis.py` | Partial (`load_menu` done) | Implements Part A CSV loading, data cleaning, and summary metrics. |
| `canteen/forecast.py` | Partial (`mae` done) | Implements Part D 7-day demand forecasting and cooking plan formatting. |
| `sql/load_db.py` | Complete | Creates `canteen.db` (`menu` and `orders` tables) from cleaned Python objects. |
| `sql/queries.sql` | Empty placeholders | Holds SQLite queries for Q1–Q5. |
| `sql/run_queries.py` | Complete | Extracts `-- Q<n>` blocks from `sql/queries.sql` and executes them on `canteen.db`. |
| `api/app.py` | Stretch skeleton | FastAPI app with `/summary` and `/items/{name}` stubs returning HTTP 501. |
| `tests/test_sample.py` | Complete | Starter pytest suite covering cleaning, metrics, forecast shape, and cooking plan. |
| `RESEARCH.md` | Template | Documents data insights, held-back 7-day validation comparison, and method choice. |
| `README.md` | Starter instructions | Project documentation and `## Your notes` section required for submission. |

---

## 5. Required Functions & SQL Queries to Implement

### Part A — `canteen/analysis.py`
1. `load_orders(path: str | Path) -> list[dict]`
   - **Input:** Path to raw `orders.csv`.
   - **Output:** `list[dict[str, str]]` of all rows in file order, preserving CSV headers as keys.
2. `clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]`
   - **Input:** Raw order rows (`list[dict]`) and menu dictionary (`{item: {"category": str, "price": float}}`).
   - **Rules:**
     - Keep only the **first** occurrence of each `order_id` (deduplicate subsequent occurrences).
     - Parse `timestamp` strictly as `"%Y-%m-%d %H:%M"` or `"%d/%m/%Y %H:%M"`; drop invalid/empty timestamps.
     - Validate `qty` as a positive integer (`> 0`); drop non-numeric, float, zero, or negative quantities.
     - Normalize `item` by collapsing internal/outer whitespace (`" ".join(s.split())`) and converting to Title Case (matching `menu` keys); drop items not in `menu`.
     - Normalize `payment` by stripping whitespace and lowercasing; must be in `{"cash", "upi", "card"}`, otherwise drop.
     - Ignore raw `price`; use `menu[item]["price"]`.
   - **Output:** `list[dict]` in file order, each dict containing exact keys:
     `{"order_id": str, "ts": datetime, "student_id": str, "item": str, "qty": int, "payment": str, "price": float}`.
3. `total_revenue(orders: list[dict]) -> float`
   - **Input:** Clean orders.
   - **Output:** `round(sum(o["qty"] * o["price"] for o in orders), 2)` (returns `0.0` if empty).
4. `top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]`
   - **Input:** Clean orders, `n` limit.
   - **Output:** Top `n` `(item, total_qty)` tuples sorted by `total_qty` descending, ties broken alphabetically by `item`.
5. `busiest_hour(orders: list[dict]) -> int`
   - **Input:** Clean orders.
   - **Output:** Hour `0..23` with the highest **order count** (number of orders, not sum of `qty`); ties broken by earliest hour.
6. `revenue_by_day(orders: list[dict]) -> dict[str, float]`
   - **Input:** Clean orders.
   - **Output:** `{"YYYY-MM-DD": round(revenue, 2), ...}` ordered chronologically by date string.

### Part B — `sql/queries.sql`
SQLite tables:
- `menu(item TEXT PRIMARY KEY, category TEXT NOT NULL, price REAL NOT NULL)`
- `orders(order_id TEXT PRIMARY KEY, ts TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL, student_id TEXT NOT NULL, item TEXT NOT NULL REFERENCES menu(item), qty INTEGER NOT NULL, payment TEXT NOT NULL)`

Required queries:
- **Q1:** Revenue per menu category, highest first. Columns: `category`, `revenue` (rounded to 2 decimals).
- **Q2:** Top 5 students by money spent, highest first (tie-break: `student_id` ASC). Columns: `student_id`, `spent` (2 decimals).
- **Q3:** Menu items nobody ordered, in alphabetical order. Column: `item`.
- **Q4:** For each day, the item sold most by quantity (tie-break: `item` alphabetically), in date order. Columns: `day`, `item`, `qty`.
- **Q5:** Share of orders paid by each payment method, percentage rounded to 1 decimal, highest first (tie-break: `payment` ASC). Columns: `payment`, `pct`.

### Part D — `canteen/forecast.py`
1. `forecast(orders: list[dict], days: int = 7) -> dict[str, dict[str, int]]`
   - **Input:** Clean orders (`list[dict]`) and `days: int = 7`.
   - **Output:** `{"YYYY-MM-DD": {item: int_qty, ...}, ...}` for the `days` consecutive dates immediately following the last order date, in chronological order. Must include every item appearing in `orders` on every date, with non-negative `int` quantities. Zero-order days between first and last order dates must be treated as `0` sold.
2. `cooking_plan(fc: dict[str, dict[str, int]]) -> list[str]`
   - **Input:** Output of `forecast()`.
   - **Output:** Alphabetically sorted list of strings (one per item), starting with:
     `"<item>: cook <total> over the next <n> days, most on <DayName> <YYYY-MM-DD> (<max_qty>)"`.

---

## 6. Required Libraries
- **Python 3.10+** (verified `Python 3.13.16` installed)
- **Standard library:** `csv`, `datetime`, `collections`, `sqlite3`, `pathlib`, `re`, `math`
- **Third-party (already in `requirements.txt`):** `pytest` (testing), `fastapi`, `httpx`, `uvicorn` (for Part C stretch / compatibility)
- **Optional numeric libraries (only if used in forecasting/research):** `numpy` (or pure standard library if sufficient and transparent; any library imported in code must be listed in `requirements.txt`).

---

## 7. Testing Requirements
1. Run starter tests via `python -m pytest -v` (currently expected to fail with `NotImplementedError`).
2. Add comprehensive custom unit tests in `tests/` covering:
   - **Part A:** Duplicates (preserving first, keeping distinct orders with same item/time), both date formats + invalid dates, item spacing/casing + unknown items, invalid/negative/decimal/missing `qty`, payment variations + invalid payments, empty datasets, ties in `top_items` and `busiest_hour`, chronological `revenue_by_day`.
   - **Part B:** Execute `sql/load_db.py` + `sql/queries.sql` against both generated data and synthetic edge-case SQLite datasets (ties in Q2/Q4/Q5, zero-order menu items for Q3, empty orders table).
   - **Part D:** Exact 7-day date continuity, missing intermediate days counted as 0, single-day or sparse item history, non-negative integer outputs, `cooking_plan` alphabetical order and format, chronological train/validation split ensuring zero future leakage.

---

## 8. Potential Implementation Challenges
1. **Strict Timestamp & Quantity Parsing:** Inputs like `"32/13/2026 25:61"`, `""`, `"1.5"`, `"-1"`, or `"not recorded"` must be safely rejected without crashing. Also, `"10"` vs `"10 "` or `None` in missing CSV fields.
2. **Duplicate vs. Valid Similar Orders:** Deduplication must key strictly on `order_id` (keep first), NOT on `(timestamp, item, student_id)` which could drop legitimate concurrent orders.
3. **Zero-Order Days in Forecasting:** If an item or the entire canteen had 0 sales on an intermediate day between `min_date` and `max_date`, ignoring that day would inflate daily averages. We must build a dense daily calendar from `min_date` to `max_date`.
4. **Trend + Weekday Seasonality in Forecasting:** Demand can exhibit both strong weekday patterns (e.g., busy weekdays vs. quiet weekends) and a gentle upward/downward trend across 8–10 weeks. A naive last-week guess suffers from high Poisson variance, whereas an unadjusted overall mean misses weekday spikes and growth.
5. **SQLite Tie-Breaking & Integer Division:** In Q5, `COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()` (or subquery total) must use floating-point division (`100.0`) to avoid SQLite integer truncation, and Q4 must break daily max-qty ties alphabetically using `ROW_NUMBER()` or correlated criteria.
6. **Git Hygiene:** `.gitignore` currently omits `data/orders.csv`, `data/menu.csv`, and `.venv/`. It must be updated before generating data or creating a virtual environment.

---

## 9. Development Plan
1. Update `.gitignore` to exclude generated CSVs (`data/orders.csv`, `data/menu.csv`), `.venv/`, and local scratch artifacts.
2. Obtain the candidate's AZ4C invitation email and run `python data/generate.py --me <email>` to generate the personal dataset.
3. Implement **Part A** (`canteen/analysis.py`) and verify against sample tests + edge cases.
4. Implement **Part B** (`sql/queries.sql`), load `canteen.db` via `sql/load_db.py`, and verify all 5 queries via `sql/run_queries.py` and pytest.
5. Conduct **Forecasting Research** on the generated dataset (holding out the final 7 days chronologically), compare at least two methods + the naive last-week baseline using `mae()` (plus RMSE/WAPE), and select the best-performing, interpretable model.
6. Implement **Part D** (`canteen/forecast.py`) and record real experimental metrics in `RESEARCH.md`.
7. Write thorough unit tests in `tests/test_canteen.py` (preserving `tests/test_sample.py`) and run `python -m pytest -v`.
8. Optionally implement **Part C** (`api/app.py`) if time permits after all required parts and tests pass.
9. Finalize `README.md`, `requirements.txt`, and `VIDEO_SCRIPT.md`, verify git status and cleanliness, and await user confirmation before any GitHub publishing.

