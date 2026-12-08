# AZ4C Campus Challenge – Level 1: Canteen Food Waste

## 1. Project Title
**AZ4C Campus Challenge – Level 1: Canteen Food Waste**

## 2. Project Overview
This project builds an end-to-end data cleaning, SQL analytics, demand forecasting, and lightweight REST API pipeline for a college canteen. Starting from raw, noisy billing CSV logs, the pipeline validates and standardizes order records in Python, loads them into a SQLite database to answer key business questions, and forecasts item-level daily demand for the next seven days as an actionable cooking plan.

## 3. Business Problem
A college canteen currently prepares the same quantity of food every day:
- On **slow days** (such as weekends), surplus food spoils and goes to waste.
- On **busy days** (such as mid-week lunch peaks), popular dishes run out early.

Historical billing exports cannot be used directly because they contain duplicate `order_id` rows, mixed date formats (`YYYY-MM-DD HH:MM` and `DD/MM/YYYY HH:MM`), inconsistent item capitalization and spacing, invalid quantities (`0`, `-1`, empty), unknown typo items, and inconsistent raw price strings.

## 4. Project Objectives
1. **Part A – Data Cleaning (Python):** Clean raw billing CSV rows, remove duplicates and broken records, standardize dates/items/payments, enforce menu prices, and compute summary KPIs.
2. **Part B – Business Analysis (SQL):** Load cleaned orders into SQLite and answer five operational SQL queries covering category revenue, top-spending students, unordered menu items, daily best-selling items, and payment method shares.
3. **Part D – 7-Day Food Demand Forecasting (Python):** Compare forecasting baselines on a chronological held-back week, select the best interpretable model, predict item-level quantities for the next 7 days, and generate a cook-friendly preparation plan.
4. **Part C – Optional Web API (FastAPI):** Expose `/summary` and `/items/{name}` endpoints over the cleaned canteen data.

## 5. Features
- **Strict, non-destructive CSV cleaning** in `canteen/analysis.py` (`load_menu`, `load_orders`, `clean`, `total_revenue`, `top_items`, `busiest_hour`, `revenue_by_day`).
- **Automated SQLite loader and query runner** (`sql/load_db.py`, `sql/queries.sql`, `sql/run_queries.py`) supporting deterministic tie-breaking and zero-order categories/items.
- **Weekday-adjusted 21-day moving average forecaster** in `canteen/forecast.py` (`forecast`, `cooking_plan`, `mae`) that accounts for zero-order intermediate days and handles sparse or short histories safely.
- **FastAPI REST service** in `api/app.py` (`GET /summary` and `GET /items/{name}` with 404 handling for unknown items).
- **Automated test suite** (`tests/test_sample.py` and `tests/test_canteen.py`) covering cleaning edge cases, SQL queries, forecasting accuracy/leakage checks, and API responses.

## 6. Technologies Used
- **Python 3.10+** (verified on Python 3.13.16; uses standard-library `csv`, `collections`, `datetime`, `pathlib`, `re`, `sqlite3`)
- **SQLite 3** (embedded relational database for Part B queries)
- **Pytest** (unit and integration testing)
- **FastAPI**, **Uvicorn**, and **HTTPX** (Part C REST API and `TestClient` tests)

## 7. Project Structure
```text
AZ4C-CAMPUS-L1-canteen-starter/
├── .gitignore               # Excludes canteen.db, generated CSVs, .venv/, caches
├── conftest.py              # Adds repository root to sys.path for pytest
├── EXECUTION_GUIDE.md       # Step-by-step commands to run and verify the project
├── PROJECT_ANALYSIS.md      # Initial starter inspection and development plan
├── README.md                # Project documentation and submission notes
├── RESEARCH.md              # Empirical forecasting comparison and experimental results
├── requirements.txt         # Third-party Python dependencies
├── api/
│   ├── __init__.py
│   └── app.py               # Part C: FastAPI endpoints (/summary, /items/{name})
├── canteen/
│   ├── __init__.py
│   ├── analysis.py          # Part A: CSV loading, cleaning, and summary metrics
│   └── forecast.py          # Part D: 7-day demand forecast and cooking plan
├── data/
│   └── generate.py          # Deterministic dataset generator (outputs gitignored CSVs)
├── sql/
│   ├── load_db.py           # Loads cleaned orders and menu into canteen.db
│   ├── queries.sql          # Part B: 5 SQL business queries (Q1–Q5)
│   └── run_queries.py       # Executes queries.sql against canteen.db
└── tests/
    ├── test_sample.py       # Starter sample tests (preserved untouched)
    └── test_canteen.py      # Extended unit and edge-case tests for Parts A–D
```

## 8. Prerequisites
- **Python 3.10 or newer**
- **Git**
- Any code editor (e.g., VS Code)

## 9. Installation and Setup

### Windows (PowerShell)
```powershell
git clone YOUR_REPOSITORY_URL
cd AZ4C-CAMPUS-L1-canteen-starter
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Linux / macOS (Bash)
```bash
git clone YOUR_REPOSITORY_URL
cd AZ4C-CAMPUS-L1-canteen-starter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 10. Dataset Generation
Generate your candidate-specific `data/menu.csv` and `data/orders.csv` using the email address from your AZ4C invitation:
```powershell
python data/generate.py --me your.email@example.com
```
*(Generated CSV files and `canteen.db` are excluded from version control via `.gitignore`.)*

## 11. How to Run the Project

### Part A & Part D — Data Cleaning, Summary Metrics, and 7-Day Forecast
```powershell
python -c "from canteen.analysis import load_menu, load_orders, clean, total_revenue, top_items, busiest_hour; from canteen.forecast import forecast, cooking_plan; menu = load_menu('data/menu.csv'); orders = clean(load_orders('data/orders.csv'), menu); print(f'Clean orders: {len(orders)} | Revenue: {total_revenue(orders):.2f} | Busiest hour: {busiest_hour(orders)}'); print('Top 3:', top_items(orders, 3)); fc = forecast(orders, days=7); print('\n'.join(cooking_plan(fc)))"
```

### Part B — Build SQLite Database and Run SQL Business Queries
```powershell
python sql/load_db.py
python sql/run_queries.py
```

### Part C (Optional Stretch) — Run the FastAPI Server
```powershell
uvicorn api.app:app --reload
```
Then open `http://127.0.0.1:8000/docs` in a browser (or query `/summary` and `/items/Samosa`).

## 12. Testing
Run the full test suite (5 starter sample tests + 12 additional edge-case tests):
```powershell
python -m pytest -v
```
Latest verified run result: **17 passed** (`tests/test_sample.py` + `tests/test_canteen.py`).

## 13. Results and Outputs
On the generated candidate dataset (`2026-07-08` to `2026-09-01`, 56 days):
- **Data Cleaning:** `3,144` raw rows cleaned down to `2,769` valid orders (`375` rows dropped: `148` duplicate `order_id`s, `118` invalid timestamps, `80` invalid quantities, `29` unknown items).
- **Summary KPIs:** Total revenue `₹153,515.00`; busiest hour `12` (noon); top 3 items: `Lemon Soda` (`615`), `Gulab Jamun` (`557`), `Cold Coffee` (`478`).
- **SQL Insights:**
  - Highest revenue category: `Meals` (`59825.0`), followed by `Drinks` (`47233.0`), `Desserts` (`30005.0`), `Snacks` (`16452.0`).
  - Unordered menu items: `Bread Pakora`, `Rasmalai`.
  - Payment split: `upi` (`37.4%`), `cash` (`36.7%`), `card` (`25.9%`).
- **Forecasting Validation (held-back week `2026-08-26` to `2026-09-01`):**
  - Simple last-week baseline MAE: `4.0408`
  - Same-weekday historical average MAE: `2.8367`
  - **Selected 21-day moving average × weekday factor MAE:** `2.6735` (**33.8% lower MAE** than the simple baseline).
- **Sample Cooking Plan Output (`2026-09-02` to `2026-09-08`):**
  ```text
  Chole Bhature: cook 21 over the next 7 days, most on Tue 2026-09-08 (5)
  Cold Coffee: cook 66 over the next 7 days, most on Wed 2026-09-02 (13)
  Fruit Custard: cook 30 over the next 7 days, most on Wed 2026-09-02 (6)
  Gulab Jamun: cook 75 over the next 7 days, most on Wed 2026-09-02 (15)
  ...
  ```

## 14. Design Decisions
- **Pure standard-library cleaning & forecasting:** Keeps dependencies minimal, gives strict control over date and integer validation, and avoids heavyweight DataFrame overhead for ~3,000 rows.
- **Deduplicate strictly by `order_id`:** Preserves legitimate concurrent orders for the same item/student while removing exact machine-generated duplicates.
- **21-day moving average × normalized weekday factor:** Captures both strong mid-week vs. weekend demand differences and recent growth across 3 full weekly cycles, with deseasonalization when history is not a multiple of 7 days.
- **SQLite `LEFT JOIN` + window functions (`ROW_NUMBER()`):** Handles zero-order categories/items cleanly and breaks daily top-item ties alphabetically in a single readable query.

## 15. Challenges Faced
1. **Strict quantity and timestamp validation:** Ensuring malformed strings (`"1.5"`, `"-1"`, `"32/13/2026 25:61"`, `"not recorded"`) and Python booleans are rejected safely without crashing.
2. **Zero-order gap days in forecasting:** Naive grouping by observed order dates ignores silent days between the first and last order; building a dense calendar matrix fixed this bias.
3. **SQLite integer division and tie-breaking:** Ensuring Q5 uses `100.0` for floating-point percentages and Q2/Q4/Q5 break ties deterministically.

## 16. Limitations
- Forecasting relies purely on historical order timestamps and quantities without external signals such as holidays, exam schedules, or weather.
- All items share a common canteen-wide weekday seasonality profile rather than item-specific day-of-week curves.
- Trailing moving averages react slightly slower than explicit trend models if demand accelerates sharply over many months.

## 17. Future Improvements
- Incorporate academic calendar flags (exams, holidays) and weather data.
- Evaluate exponentially weighted moving averages (EWMA) or damped Holt-Winters smoothing as multi-semester history accumulates.
- Add waste vs. stock-out cost weighting so preparation buffers reflect item perishability and margin.

## 18. AI Usage Disclosure
AI coding assistance (Antigravity / Gemini) was used as a development and mentoring aid during this assignment for:
- Reviewing the starter codebase requirements and planning edge cases,
- Drafting and refactoring Python functions, SQL queries, FastAPI endpoints, and unit tests,
- Structuring and proofreading `PROJECT_ANALYSIS.md`, `RESEARCH.md`, and `README.md`.

All generated code, SQL queries, forecasting benchmarks, and documentation metrics were executed and verified directly against the local Python environment and generated dataset.

## 19. Author / Assignment Information
- **Challenge:** AZ4C Campus Challenge
- **Role:** Data & AI Intern
- **Track:** Level 1 – Canteen Food Waste

## Your notes
- **How to run:** See Sections 9–12 above (`python data/generate.py --me <email>`, `python sql/load_db.py`, `python sql/run_queries.py`, `python -m pytest -v`, and `uvicorn api.app:app --reload`).
- **What was challenging and how it was solved:** Handling strict timestamp/quantity validation without over-deduplicating distinct concurrent orders, preserving zero-order days in time-series aggregation, and beating the naive last-week forecast baseline reliably across multiple chronological validation folds using a 21-day moving average scaled by normalized weekday factors.
- **What I would improve with more time:** Add campus event/exam calendar features, exponential decay weighting, and spoilage-aware safety buffers.
- **AI tools used:** Antigravity (Gemini) assisted with code structuring, edge-case testing, benchmark scripting, and documentation, with all outputs verified by running the actual code and `pytest` suite locally.
