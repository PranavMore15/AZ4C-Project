-- Part B: write one query under each question. Tables: menu(item, category, price) and
-- orders(order_id, ts, day, hour, student_id, item, qty, payment). Money = qty * the menu's price.

-- Q1 Revenue per menu category, highest first. Columns: category, revenue (rounded to 2 decimals).
SELECT menu.category, ROUND(SUM(orders.qty * menu.price), 2) AS revenue
FROM orders
JOIN menu ON orders.item = menu.item
GROUP BY menu.category
ORDER BY revenue DESC;


-- Q2 The top 5 students by money spent, highest first (a tie: by student_id). Columns: student_id, spent (2 decimals).
SELECT orders.student_id, ROUND(SUM(orders.qty * menu.price), 2) AS spent
FROM orders
JOIN menu ON orders.item = menu.item
GROUP BY orders.student_id
ORDER BY spent DESC
LIMIT 5;


-- Q3 The menu items nobody ordered, in alphabetical order. Column: item.
SELECT item
FROM menu
WHERE item NOT IN (SELECT DISTINCT item FROM orders)
ORDER BY item;


-- Q4 For each day, the item sold most by quantity (a tie: the item first alphabetically), in date order.
--    Columns: day, item, qty.
SELECT day, item, qty
FROM (
    SELECT day, item, SUM(qty) AS qty,
           ROW_NUMBER() OVER (PARTITION BY day ORDER BY SUM(qty) DESC) AS r
    FROM orders
    GROUP BY day, item
)
WHERE r = 1;


-- Q5 The share of orders paid by each payment method, as a percentage rounded to 1 decimal, highest first
--    (a tie: by payment). Columns: payment, pct.
SELECT payment, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 1) AS pct
FROM orders
GROUP BY payment
ORDER BY pct DESC;
