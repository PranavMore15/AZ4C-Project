-- Part B: write one query under each question. Tables: menu(item, category, price) and
-- orders(order_id, ts, day, hour, student_id, item, qty, payment). Money = qty * the menu's price.

-- Q1 Revenue per menu category, highest first. Columns: category, revenue (rounded to 2 decimals).
select menu.category, round(coalesce(sum(orders.qty * menu.price), 0), 2) as revenue
from menu left join orders on orders.item = menu.item
group by menu.category order by revenue desc, menu.category asc;

-- Q2 The top 5 students by money spent, highest first (a tie: by student_id). Columns: student_id, spent (2 decimals).
select orders.student_id, round(sum(orders.qty * menu.price), 2) as spent
from orders, menu where orders.item = menu.item
group by orders.student_id order by spent desc, orders.student_id asc limit 5;

-- Q3 The menu items nobody ordered, in alphabetical order. Column: item.
select item from menu where item not in (select distinct item from orders) order by item;

-- Q4 For each day, the item sold most by quantity (a tie: the item first alphabetically), in date order.
--    Columns: day, item, qty.
select a.day, a.item, a.qty
from (select day, item, sum(qty) as qty from orders group by day, item) a
where not exists (
  select 1 from (select day, item, sum(qty) as qty from orders group by day, item) b
  where b.day = a.day and (b.qty > a.qty or (b.qty = a.qty and b.item < a.item))
)
order by a.day;

-- Q5 The share of orders paid by each payment method, as a percentage rounded to 1 decimal, highest first
--    (a tie: by payment). Columns: payment, pct.
select payment, round(count(*) * 100.0 / (select count(*) from orders), 1) as pct
from orders group by payment order by pct desc, payment asc;
