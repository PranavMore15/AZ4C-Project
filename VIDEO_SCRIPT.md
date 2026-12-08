# Video Presentation Script (3–5 Minutes)
**AZ4C Campus Challenge – Level 1: Canteen Food Waste**

*(Tip: Keep your terminal, VS Code, and `RESEARCH.md` open before hitting record. Speak clearly at a steady pace—target around 3.5 to 4.5 minutes total.)*

---

## Part 1 – Introduction (~30 seconds)
**Screen:** Show the project folder in VS Code (`canteen/`, `sql/`, `tests/`, `RESEARCH.md`, `README.md`).

**Script:**
> "Hello! I am [Your Name], and I am applying for the Data & AI Intern role at AZ4C. Today I'll walk you through my Level 1 submission: **Canteen Food Waste**.
>
> The project takes messy canteen billing CSV data, cleans it in Python, analyzes business questions using SQLite, forecasts food demand for the next seven days, and exposes summary endpoints via FastAPI."

---

## Part 2 – Business Problem (~30 seconds)
**Screen:** Show `README.md` or raw sample rows from `data/orders.csv`.

**Script:**
> "Right now, the college canteen cooks the same quantity of food every day. On slow days like Sundays, excess food gets thrown away, and on busy mid-week days like Tuesdays and Wednesdays, popular items run out early.
>
> On top of that, the billing machine exports messy logs: duplicate order IDs, two different date formats, extra spaces and mixed capitalization in item names, invalid quantities like zero or negative one, and inconsistent price formatting."

---

## Part 3 – Project Demonstration (~2 minutes)

### 3A. Project Structure & Tests
**Screen:** Terminal in the project root. Run:
```powershell
python -m pytest -v
```
**Script:**
> "Let's start by running the automated test suite with `python -m pytest -v`. All 17 tests pass—covering the 5 starter tests plus 12 custom tests for duplicate handling, malformed dates, SQL tie-breaking, zero-order days in forecasting, and the FastAPI endpoints."

### 3B. Data Cleaning (Part A) & 7-Day Forecast (Part D)
**Screen:** Terminal. Run:
```powershell
python -c "from canteen.analysis import load_menu, load_orders, clean, total_revenue, top_items, busiest_hour; from canteen.forecast import forecast, cooking_plan; menu = load_menu('data/menu.csv'); orders = clean(load_orders('data/orders.csv'), menu); print(f'Clean orders: {len(orders)} | Revenue: {total_revenue(orders):.2f} | Busiest hour: {busiest_hour(orders)}'); print('Top 3:', top_items(orders, 3)); fc = forecast(orders, days=7); print('\n'.join(cooking_plan(fc)))"
```
**Script:**
> "Next, I'll run Part A and Part D on my generated dataset. Out of 3,144 raw rows, `clean()` removes 375 broken or duplicate records—leaving 2,769 valid orders totaling ₹153,515.00, with 12 PM as the busiest hour and Lemon Soda as the top-selling item.
>
> Below that, `forecast()` predicts daily quantities for all 14 active items across the next seven days (`2026-09-02` to `2026-09-08`), and `cooking_plan()` summarizes how much total of each dish to prepare and which day will be busiest—for example, Lemon Soda peaks on Wednesday with 16 units."

### 3C. SQL Business Analysis (Part B)
**Screen:** Terminal. Run:
```powershell
python sql/load_db.py
python sql/run_queries.py
```
**Script:**
> "Now let's load the cleaned data into SQLite using `sql/load_db.py` and run our five business queries with `sql/run_queries.py`. We immediately see that Meals generate the highest category revenue (₹59,825), the top 5 spending students, the two menu items nobody ordered (Bread Pakora and Rasmalai), the best-selling item for each day using `ROW_NUMBER()`, and the payment split across UPI (37.4%), cash (36.7%), and card (25.9%)."

---

## Part 4 – One Design Decision (~45 seconds)
**Screen:** Open `RESEARCH.md` (Section 5 results table) and `canteen/forecast.py`.

**Script:**
> "The most important design decision was choosing how to forecast next week's demand. Before picking a model, I held out the final 7 days of my dataset and tested several methods strictly on earlier weeks so there was zero future leakage.
>
> A naive last-week guess ('next Monday equals last Monday') gave an MAE of 4.04 because single-day counts fluctuate heavily. Using an all-weeks same-weekday average improved MAE to 2.84, but because canteen demand grew from 472 units in Week 1 to nearly 600 units by Weeks 6 to 8, older weeks pulled the average down.
>
> I chose a **21-day moving average multiplied by normalized weekday factors**. It uses the last three full weeks to capture recent demand level while scaling up for busy mid-week days and down for slow weekends. On the held-back week, it achieved the lowest MAE of **2.67**—a **33.8% reduction in error** compared to the naive baseline—and it is very easy to explain to a canteen manager."

---

## Part 5 – Conclusion (~30 seconds)
**Screen:** Return to `README.md` or terminal summary.

**Script:**
> "Overall, this pipeline turns raw, unreliable billing logs into clean analytics, clear SQL answers, and an accurate 7-day cooking plan that helps reduce both food waste and stock-outs.
>
> With more time, I would incorporate campus holiday and exam schedules, weather data for cold drinks, and spoilage-aware safety buffers. Thank you for watching!"

