# Research Note: Canteen Data Cleaning, SQL Analytics, and Demand Forecasting

## 1. Introduction
College canteens face a daily trade-off between **food waste** and **stock-outs**. Preparing a fixed batch size every day leads to leftover perishable food on slow days (especially weekends) and shortages during peak mid-week lunch rushes. Meanwhile, raw billing CSV exports are noisy—containing duplicate transactions, mixed date formats, inconsistent item spelling/casing, broken quantities, and unreliable raw price strings.

The objective of this project is to build a reliable end-to-end analytics pipeline that:
1. Cleans raw order logs in Python (**Part A**),
2. Answers operational business questions in SQLite (**Part B**), and
3. Forecasts item-level demand for the next 7 days (**Part D**) so the canteen manager receives an actionable daily cooking plan.

---

## 2. Data Cleaning Research (Part A)

### Approaches Compared
1. **Pure Python Standard Library (`csv` + explicit validation helpers):**
   - *How it works:* Streams rows from `csv.DictReader`, checks `order_id` against a `seen_ids` set, parses timestamps strictly against `%Y-%m-%d %H:%M` and `%d/%m/%Y %H:%M`, validates positive integer `qty` without accepting floats/booleans, collapses whitespace and matches item names case-insensitively against `menu`, normalizes `payment`, and replaces raw price with `menu[item]["price"]`.
   - *Advantages:* Zero external runtime dependencies, exact control over validation order and edge cases (e.g., rejecting `"1.5"` or `True` as quantities), deterministic preservation of file order, and fast execution on thousands of rows.
   - *Disadvantages:* Requires writing explicit parsing helpers instead of relying on DataFrame vectorized methods.
2. **Pandas-based Cleaning (`pandas.read_csv` + vectorized string/datetime ops):**
   - *How it works:* Loads CSV into a `DataFrame`, applies `drop_duplicates(subset=["order_id"], keep="first")`, parses timestamps via `pd.to_datetime(..., format="mixed", dayfirst=...)`, coerces numeric quantities, and filters rows before converting back to `list[dict]`.
   - *Advantages:* Concise for multi-megabyte tabular transformations and built-in exploratory statistics.
   - *Disadvantages:* `pd.to_datetime` can silently misparse ambiguous dates or accept unexpected formats unless constrained per format; `pandas` adds a heavy installation footprint (~100+ MB) for a ~3,100-row CSV that must ultimately be returned as a Python `list[dict]`.

### Selected Approach
**Pure Python Standard Library** was selected in `canteen/analysis.py`. It enforces strict format validation (only the two specified timestamp formats, strict positive integers, exact menu canonicalization), avoids heavy dependency overhead, and keeps the pipeline easy to debug and verify.

### Specific Messy-Data Decisions
- **Duplicate detection:** Deduplicate strictly on `order_id` (`keep first`), not on `(timestamp, item, student_id)`, so two distinct orders placed for the same item in the same minute are never mistakenly deleted.
- **Inconsistent dates:** Attempt `datetime.strptime` with `"%Y-%m-%d %H:%M"` then `"%d/%m/%Y %H:%M"`; reject empty, out-of-range (`"32/13/2026 25:61"`), or unrecognized formats.
- **Item standardization:** Collapse repeated spaces (`" ".join(s.split())`) and perform case-folded lookup against `menu` keys; drop non-menu typos (`"Pizza"`, `"Momos"`, `"Burger"`).
- **Price integrity:** Ignore raw price formatting (`"₹15"`, `"15.00"`) and use the authoritative `menu` price.

---

## 3. SQL Analysis Research (Part B)
Cleaned orders and menu items are loaded into SQLite (`canteen.db`) via `sql/load_db.py` with normalized tables `menu(item, category, price)` and `orders(order_id, ts, day, hour, student_id, item, qty, payment)`.

Key SQL techniques used in `sql/queries.sql`:
- **JOINs and NULL handling:**
  - *Q1 (Category revenue):* Uses `LEFT JOIN orders ON o.item = m.item` with `COALESCE(SUM(o.qty * m.price), 0.0)` instead of an `INNER JOIN`, ensuring categories with zero orders still appear with `0.0` revenue rather than disappearing silently.
  - *Q3 (Unordered items):* Uses `LEFT JOIN orders ... WHERE o.order_id IS NULL` (an alternative is `NOT EXISTS`), cleanly identifying menu items with zero sales (`Bread Pakora` and `Rasmalai` in this dataset).
- **Aggregation & Deterministic Tie-Breaking:**
  - *Q2 (Top 5 students):* Joins `orders` with `menu` to compute `ROUND(SUM(o.qty * m.price), 2)` grouped by `student_id`, ordered by `spent DESC, student_id ASC LIMIT 5`.
  - *Q4 (Top item per day):* Uses a CTE (`daily_item_totals`) followed by the window function `ROW_NUMBER() OVER (PARTITION BY day ORDER BY qty DESC, item ASC)`. An alternative correlated subquery (`HAVING qty = MAX(...)`) is less readable and requires a second aggregation to break alphabetical ties.
- **Floating-Point Percentage Share:**
  - *Q5 (Payment share):* Computes `ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)`. Multiplying by `100.0` prevents SQLite integer-division truncation, and using a window total avoids repeating a scalar subquery.

---

## 4. Forecasting Research (Part D)

### What I Noticed in the Data
Inspecting the cleaned dataset (`2026-07-08` to `2026-09-01`, 56 days / 8 full weeks) revealed two clear patterns:
1. **Strong weekday seasonality:** Mid-week days (Tuesday `111.50` units/day and Wednesday `110.12` units/day) sell nearly **4.7×** more units than Sunday (`23.50` units/day), while Monday (`85.88`), Thursday (`83.12`), Friday (`84.00`), and Saturday (`58.38`) sit in between.
2. **Steady upward growth over time:** Weekly total units sold increased from **472 units (`67.4/day`)** in Week 1 (`2026-07-08` to `2026-07-14`) to **597 units (`85.3/day`)** in Week 8 (`2026-08-26` to `2026-09-01`), peaking at `602` units in Week 6.

### Methods Compared
To compare methods fairly without future data leakage, I held out the final 7 days (**`2026-08-26` to `2026-09-01`**) and trained every method strictly on the preceding 49 days (`2026-07-08` to `2026-08-25`, 2,399 clean orders). Errors were measured across all 14 sold items × 7 days (98 item-day predictions) using `mae()` plus RMSE and WAPE:

1. **Simple guess (Last week's same day):** Predicts `y(t) = y(t - 7)`.
   - *Pros:* Zero tuning, captures weekday pattern.
   - *Cons:* Very noisy for individual items because single-day counts fluctuate heavily around their mean.
2. **Same-weekday average (all prior weeks):** Average of all historical observations on the matching weekday.
   - *Pros:* Smooths out single-day noise.
   - *Cons:* Weights older weeks (Week 1 at 67.4/day) equally with recent weeks (Weeks 5–7 at ~83.5/day), slightly under-predicting growing demand.
3. **14-day moving average × weekday factor:** Each item's recent 14-day mean multiplied by a normalized global weekday multiplier.
   - *Pros:* Reacts quickly to recent demand shifts and shares weekday seasonality across all items for low variance.
   - *Cons:* Only 2 samples per weekday in the recent level window.
4. **21-day moving average × weekday factor:** Each item's recent 21-day (3 full weeks) mean multiplied by the normalized global weekday multiplier (with deseasonalization fallback if `< 21` days or non-multiple of 7).
   - *Pros:* Balances recency (last 3 weeks) with stability (3 full weekday cycles), prevents single-item weekday overfitting, and works smoothly even with short histories or missing intermediate days.
   - *Cons:* Does not extrapolate steep linear trends beyond the 21-day window.
5. **Global linear trend + weekday factor + item share:** Fits an OLS line to deseasonalized daily total demand over time and allocates predicted daily totals by item share and weekday factor.
   - *Pros:* Explicitly extrapolates linear growth.
   - *Cons:* Assumes constant item mix and can over-extrapolate if recent history has an unusual dip or spike.
6. **Per-item linear trend + weekday factor:** Fits a separate OLS trend per item on deseasonalized series.
   - *Pros:* Captures item-specific growth/decline.
   - *Cons:* High variance for low-volume items (`Samosa`, `Masala Chai`), leading to worse out-of-sample error.

---

## 5. Experimental Results

### Data Cleaning Results (`data/orders.csv`)
| Metric | Count | Share of Raw Rows |
| --- | --- | --- |
| Raw rows loaded | 3,144 | 100.00% |
| Duplicate `order_id` rows removed | 148 | 4.71% |
| Invalid or missing timestamps dropped | 118 | 3.75% |
| Invalid quantities (`<= 0` or empty) dropped | 80 | 2.54% |
| Unknown/typo item names dropped | 29 | 0.92% |
| Invalid payment methods dropped | 0 | 0.00% |
| **Valid clean orders retained** | **2,769** | **88.07%** |

### Held-Back 7-Day Validation (`2026-08-26` to `2026-09-01`)
| Method | How it works, in one line | MAE (`mae()`) | RMSE | WAPE |
| --- | --- | --- | --- | --- |
| Simple guess: last week's same day | Next Monday = last Monday | 4.0408 | 5.4995 | 66.33% |
| Same-weekday average | Average of all past matching weekdays | 2.8367 | 3.8624 | 46.57% |
| 14-day moving avg × weekday factor | Recent 14-day item mean × weekday multiplier | 2.7449 | 3.7348 | 45.06% |
| **21-day moving avg × weekday factor (Selected)** | **Recent 21-day item mean × weekday multiplier** | **2.6735** | **3.7115** | **43.89%** |
| Global trend + weekday + item share | OLS trend on deseasonalized totals × item share | 2.6837 | 3.6770 | 44.05% |
| Per-item trend + weekday factor | Separate OLS trend per item × weekday factor | 2.7755 | 4.0431 | 45.56% |

### Rolling 3-Week Backtest Stability (3 Non-Overlapping 7-Day Folds)
| Method | Fold 1 MAE (`08-26..09-01`) | Fold 2 MAE (`08-19..08-25`) | Fold 3 MAE (`08-12..08-18`) | 3-Fold Mean MAE |
| --- | --- | --- | --- | --- |
| Simple guess | 4.0408 | 3.7245 | 3.7857 | 3.8503 |
| Same-weekday average | 2.8367 | 3.0102 | 2.8367 | 2.8946 |
| 14-day moving avg × weekday factor | 2.7449 | 2.8878 | 2.6837 | 2.7721 |
| **21-day moving avg × weekday factor** | **2.6735** | **2.8980** | **2.6429** | **2.7381** |
| Global trend + weekday + item share | 2.6837 | 3.0408 | 2.7347 | 2.8197 |
| Per-item trend + weekday factor | 2.7755 | 2.9592 | 2.8980 | 2.8776 |

---

## 6. Final Approach Selection & Key Result
I chose the **21-day moving average × normalized weekday factor** in `canteen/forecast.py`:
- **Lowest MAE:** On the held-back week (`2026-08-26` to `2026-09-01`), its MAE is **2.6735**, which is **33.8% lower** than the simple last-week guess (`4.0408`), and it achieved the lowest 3-fold rolling average MAE (`2.7381`).
- **Clear to explain to the canteen manager:** *"For each dish, we take its average daily sales over the last 3 weeks so recent popularity is reflected, and scale it up on busy days like Tuesday/Wednesday and down on slow days like Sunday."*
- **Safe on edge cases:** Uses pure Python standard library, accounts for zero-order intermediate days, avoids wild extrapolation on short histories (`< 21` days), and always returns non-negative integers.

---

## 7. Limitations
1. **No external calendar features:** Exam weeks, public holidays, campus festivals, and weather (e.g., hot days boosting `Cold Coffee`/`Lemon Soda`) are not present in the historical CSV.
2. **Lag on steep sustained trends:** A 21-day trailing average lags slightly behind rapid multi-month growth compared to an explicit trend model if demand rises steeply every week.
3. **Item-invariant weekday profile:** All items share the same overall canteen weekday multipliers rather than item-specific weekday curves (which would require much larger sample sizes per item to avoid overfitting).

---

## 8. What I Would Try Next (Future Improvements)
1. **Campus calendar & weather integration:** Add binary flags for holidays, exam weeks, and semester breaks, plus daily temperature/rain data.
2. **Exponential smoothing / damped Holt-Winters:** Weight recent weeks smoothly (`alpha` decay) with a damped trend so growth is captured without linear over-extrapolation.
3. **Asymmetric waste vs. stock-out buffer:** Optimize preparation quantities using a newsvendor/quantile objective when per-item spoilage cost differs from lost-sale cost.
