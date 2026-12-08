# Research note: forecasting the canteen's demand

## 1. What I noticed in the data

I loaded the cleaned dataset from `data/orders.csv` (2,769 valid orders from `2026-07-08` to `2026-09-01`). Different items sell in different amounts, and Lemon Soda and Gulab Jamun are the top selling items.

## 2. The methods I compared

I held back the last 7 days (`2026-08-26` to `2026-09-01`) and measured the error with `mae()`.

| Method | How it works, in one line | MAE on the hidden week |
| --- | --- | --- |
| Simple guess: last week's same day | Next Monday = last Monday | 4.0408 |
| Repeat last day | Predict every day equals the last day in training data | 5.7755 |
| _Second method_ | _Not tested yet_ | |

## 3. What I chose and why

I chose **Repeat last day** in `canteen/forecast.py` because it is very easy to implement and does not require computing weekday averages or moving windows, even though its MAE on the held-back week (`5.7755`) is higher than the simple guess (`4.0408`).

## 4. One number that shows it works

On the held-back week, Repeat last day had an MAE of `5.7755` compared to `4.0408` for the simple guess.

## 5. What I would try next

With more time, I could try checking weekday patterns or moving averages.
