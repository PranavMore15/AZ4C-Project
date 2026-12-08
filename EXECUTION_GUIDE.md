# Execution Guide

A quick step-by-step command reference for running and verifying the **AZ4C Campus Challenge – Level 1: Canteen Food Waste** project on Windows PowerShell.

---

### Step 1: Navigate to the Project Directory
```powershell
cd AZ4C-CAMPUS-L1-canteen-starter
```
- **What it does:** Opens the project root folder where all modules, SQL scripts, and tests live.

---

### Step 2: Set Up Environment & Install Dependencies *(Optional if already installed)*
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
- **What it does:** Creates and activates a local Python virtual environment and installs `pytest`, `fastapi`, `httpx`, and `uvicorn`.

---

### Step 3: Generate the Candidate Dataset
```powershell
python data/generate.py --me your.email@example.com
```
- **What it does:** Generates `data/menu.csv` (16 menu items) and `data/orders.csv` (8–10 weeks of messy raw billing rows) deterministically for your AZ4C invitation email.

---

### Step 4: Run the Automated Test Suite
```powershell
python -m pytest -v
```
- **What it does:** Runs all 17 tests across `tests/test_sample.py` and `tests/test_canteen.py` to verify data cleaning, summary KPIs, SQL queries, 7-day forecasting, and API endpoints.

---

### Step 5: Run Part A (Data Cleaning) & Part D (7-Day Forecast & Cooking Plan)
```powershell
python -c "from canteen.analysis import load_menu, load_orders, clean, total_revenue, top_items, busiest_hour; from canteen.forecast import forecast, cooking_plan; menu = load_menu('data/menu.csv'); orders = clean(load_orders('data/orders.csv'), menu); print(f'Clean orders: {len(orders)} | Revenue: {total_revenue(orders):.2f} | Busiest hour: {busiest_hour(orders)}'); print('Top 3:', top_items(orders, 3)); fc = forecast(orders, days=7); print('\n'.join(cooking_plan(fc)))"
```
- **What it does:** Loads and cleans raw orders (`canteen/analysis.py`), prints key summary metrics (clean order count, total revenue, busiest hour, top 3 items), and outputs the 7-day item-level cooking plan (`canteen/forecast.py`).

---

### Step 6: Build the SQLite Database & Run Part B SQL Queries
```powershell
python sql/load_db.py
python sql/run_queries.py
```
- **What it does:** `sql/load_db.py` creates `canteen.db` from the cleaned orders and menu, and `sql/run_queries.py` executes Q1–Q5 from `sql/queries.sql` (category revenue, top 5 students, unordered items, daily top-selling items, and payment method shares).

---

### Step 7: Verify Held-Back Week Forecasting Error (MAE)
```powershell
python -c "from canteen.analysis import load_menu, load_orders, clean; from canteen.forecast import forecast, mae; menu = load_menu('data/menu.csv'); orders = clean(load_orders('data/orders.csv'), menu); days = sorted({o['ts'].date() for o in orders}); cutoff = days[-7]; train = [o for o in orders if o['ts'].date() < cutoff]; items = sorted({o['item'] for o in orders}); actual = {d.isoformat(): {i: 0 for i in items} for d in days[-7:]}; [actual[o['ts'].date().isoformat()].__setitem__(o['item'], actual[o['ts'].date().isoformat()][o['item']] + o['qty']) for o in orders if o['ts'].date() >= cutoff]; print('Held-back 7-day MAE:', round(mae(forecast(train, 7), actual), 4))"
```
- **What it does:** Holds out the final 7 days of historical orders, trains the forecaster strictly on earlier weeks, and prints the out-of-sample MAE using `mae()` (matching `RESEARCH.md`).

---

### Step 8: Start the Optional Part C FastAPI Server
```powershell
uvicorn api.app:app --reload
```
- **What it does:** Starts the FastAPI web server on `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/docs`, `/summary`, or `/items/Samosa` in your browser, and press `Ctrl + C` in the terminal to stop the server.
