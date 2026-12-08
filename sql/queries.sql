-- Part B: write one query under each question. Tables: menu(item, category, price) and
-- orders(order_id, ts, day, hour, student_id, item, qty, payment). Money = qty * the menu's price.

-- Q1 Revenue per menu category, highest first. Columns: category, revenue (rounded to 2 decimals).
-- Answers: How much total revenue each menu category generates, including categories with zero orders.
SELECT
    m.category,
    ROUND(COALESCE(SUM(o.qty * m.price), 0.0), 2) AS revenue
FROM menu AS m
LEFT JOIN orders AS o
    ON o.item = m.item
GROUP BY m.category
ORDER BY revenue DESC, m.category ASC;


-- Q2 The top 5 students by money spent, highest first (a tie: by student_id). Columns: student_id, spent (2 decimals).
-- Answers: Which five students spent the most money overall in the canteen.
SELECT
    o.student_id,
    ROUND(SUM(o.qty * m.price), 2) AS spent
FROM orders AS o
INNER JOIN menu AS m
    ON m.item = o.item
GROUP BY o.student_id
ORDER BY spent DESC, o.student_id ASC
LIMIT 5;


-- Q3 The menu items nobody ordered, in alphabetical order. Column: item.
-- Answers: Which items on the menu have zero recorded orders so the manager can review them.
SELECT
    m.item
FROM menu AS m
LEFT JOIN orders AS o
    ON o.item = m.item
WHERE o.order_id IS NULL
ORDER BY m.item ASC;


-- Q4 For each day, the item sold most by quantity (a tie: the item first alphabetically), in date order.
--    Columns: day, item, qty.
-- Answers: What the single top-selling menu item by quantity was on each operating day.
WITH daily_item_totals AS (
    SELECT
        day,
        item,
        SUM(qty) AS qty
    FROM orders
    GROUP BY day, item
),
ranked_items AS (
    SELECT
        day,
        item,
        qty,
        ROW_NUMBER() OVER (
            PARTITION BY day
            ORDER BY qty DESC, item ASC
        ) AS rn
    FROM daily_item_totals
)
SELECT
    day,
    item,
    qty
FROM ranked_items
WHERE rn = 1
ORDER BY day ASC;


-- Q5 The share of orders paid by each payment method, as a percentage rounded to 1 decimal, highest first
--    (a tie: by payment). Columns: payment, pct.
-- Answers: What percentage of total orders were paid via each payment method.
SELECT
    payment,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct
FROM orders
GROUP BY payment
ORDER BY pct DESC, payment ASC;
