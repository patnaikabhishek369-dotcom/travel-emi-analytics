CREATE DATABASE IF NOT EXISTS travel_emi;
USE travel_emi;

DROP TABLE IF EXISTS emi_schedule;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  user_id INT PRIMARY KEY, city VARCHAR(30), age_group VARCHAR(10),
  income_band VARCHAR(10), channel VARCHAR(20), signup_date DATE,
  recency INT NULL, frequency INT NULL, monetary DECIMAL(12,2) NULL,
  score INT NULL, segment VARCHAR(15) NULL);

CREATE TABLE bookings (
  booking_id INT PRIMARY KEY, user_id INT, category VARCHAR(30), destination VARCHAR(30),
  booking_date DATE, travel_date DATE, amount INT, margin_pct DECIMAL(4,2),
  status VARCHAR(15), payment_mode VARCHAR(10), booking_month CHAR(7),
  lead_days INT, net_revenue DECIMAL(12,2),
  INDEX (user_id), INDEX (booking_date));

CREATE TABLE emi_schedule (
  emi_id INT PRIMARY KEY, booking_id INT, installment_no INT, due_date DATE,
  emi_amount INT, status VARCHAR(12), paid_date DATE NULL,
  days_late INT, is_defaulted TINYINT, user_id INT, income_band VARCHAR(10),
  INDEX (booking_id));
  
  SELECT 'users' t, COUNT(*) n FROM users
UNION ALL SELECT 'bookings', COUNT(*) FROM bookings
UNION ALL SELECT 'emi_schedule', COUNT(*) FROM emi_schedule;

USE travel_emi;

-- Q1. Business KPIs

SELECT COUNT(*) AS bookings,
       SUM(status = 'Completed') AS completed,
       ROUND(100 * SUM(status = 'Cancelled') / COUNT(*), 1) AS cancel_pct,
       ROUND(SUM(net_revenue)) AS net_revenue,
       ROUND(SUM(CASE WHEN status = 'Completed' THEN amount END)) AS gross_value
FROM bookings;

-- Q2. Monthly revenue with month-on-month growth (CTE + LAG)

WITH m AS (
  SELECT booking_month, SUM(net_revenue) AS rev
  FROM bookings GROUP BY booking_month)
SELECT booking_month,
       ROUND(rev) AS net_revenue,
       ROUND(100 * (rev - LAG(rev) OVER (ORDER BY booking_month))
                 / LAG(rev) OVER (ORDER BY booking_month), 1) AS mom_growth_pct
FROM m
ORDER BY booking_month;

-- Q3. 3-month rolling average (window frame)

WITH m AS (
  SELECT booking_month, SUM(net_revenue) AS rev
  FROM bookings GROUP BY booking_month)
SELECT booking_month,
       ROUND(rev) AS net_revenue,
       ROUND(AVG(rev) OVER (ORDER BY booking_month
                            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)) AS rolling_3m_avg
FROM m
ORDER BY booking_month;

-- Q4. Top 3 destinations in each category (RANK + PARTITION BY)

WITH d AS (
  SELECT category, destination, SUM(net_revenue) AS rev
  FROM bookings GROUP BY category, destination),
r AS (
  SELECT category, destination, rev,
         RANK() OVER (PARTITION BY category ORDER BY rev DESC) AS rnk
  FROM d)
SELECT category, destination, ROUND(rev) AS net_revenue, rnk
FROM r
WHERE rnk <= 3
ORDER BY category, rnk;

-- Q5. Category scorecard

SELECT category,
       COUNT(*) AS bookings,
       ROUND(AVG(amount)) AS avg_ticket,
       ROUND(SUM(net_revenue)) AS net_revenue,
       ROUND(100 * SUM(status = 'Cancelled') / COUNT(*), 1) AS cancel_pct,
       ROUND(100 * SUM(net_revenue) / SUM(CASE WHEN status = 'Completed' THEN amount END), 1) AS margin_pct
FROM bookings
GROUP BY category
ORDER BY net_revenue DESC;

USE travel_emi;

-- Q6. EMI default and late rate by income band

SELECT income_band,
       COUNT(*) AS instalments,
       SUM(is_defaulted) AS defaults,
       ROUND(100 * AVG(is_defaulted), 1) AS default_pct,
       ROUND(100 * SUM(status = 'Late') / COUNT(*), 1) AS late_pct
FROM emi_schedule
GROUP BY income_band
ORDER BY default_pct DESC;

-- Q7. Payment behaviour buckets (CASE + window total)

SELECT CASE WHEN status = 'Defaulted' THEN '4. Defaulted'
            WHEN days_late = 0 THEN '1. On time'
            WHEN days_late <= 7 THEN '2. 1-7 days late'
            ELSE '3. 8+ days late' END AS payment_bucket,
       COUNT(*) AS instalments,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM emi_schedule
GROUP BY payment_bucket
ORDER BY payment_bucket;

-- Q8. EMI vs full payment: does EMI lift ticket size?

SELECT payment_mode,
       COUNT(*) AS bookings,
       ROUND(AVG(amount)) AS avg_ticket,
       ROUND(100 * SUM(status = 'Cancelled') / COUNT(*), 1) AS cancel_pct,
       ROUND(SUM(net_revenue)) AS net_revenue
FROM bookings
GROUP BY payment_mode;

-- Q9. High-risk EMI bookings (2+ missed instalments) and money at risk

WITH b AS (
		    SELECT booking_id, income_band,
         SUM(is_defaulted) AS missed,
         SUM(CASE WHEN is_defaulted = 1 THEN emi_amount ELSE 0 END) AS unpaid
  FROM emi_schedule
  GROUP BY booking_id, income_band)
SELECT income_band,
       COUNT(*) AS emi_bookings,
       SUM(missed >= 2) AS high_risk_bookings,
       ROUND(100 * SUM(missed >= 2) / COUNT(*), 1) AS high_risk_pct,
       ROUND(SUM(unpaid)) AS unpaid_amount
FROM b
GROUP BY income_band
ORDER BY high_risk_pct DESC;

-- Q10. Cumulative unpaid EMI amount by month (running total)

WITH x AS (
  SELECT DATE_FORMAT(due_date, '%Y-%m') AS due_month,
         SUM(CASE WHEN is_defaulted = 1 THEN emi_amount ELSE 0 END) AS unpaid
  FROM emi_schedule
  WHERE due_date <= '2026-06-30'
  GROUP BY due_month)
SELECT due_month,
       ROUND(unpaid) AS unpaid,
       ROUND(SUM(unpaid) OVER (ORDER BY due_month)) AS cumulative_unpaid
FROM x
ORDER BY due_month DESC;

USE travel_emi;

-- Q11. Revenue by RFM segment (window share of total)

SELECT u.segment,
       COUNT(DISTINCT u.user_id) AS customers,
       ROUND(SUM(b.net_revenue)) AS net_revenue,
       ROUND(100 * SUM(b.net_revenue) / SUM(SUM(b.net_revenue)) OVER (), 1) AS revenue_share_pct
FROM users u
JOIN bookings b ON b.user_id = u.user_id
WHERE u.segment IS NOT NULL
GROUP BY u.segment
ORDER BY net_revenue DESC;

-- Q12. Acquisition channel quality

SELECT u.channel,
       COUNT(DISTINCT u.user_id) AS customers,
       COUNT(b.booking_id) AS bookings,
       ROUND(SUM(b.net_revenue) / COUNT(DISTINCT u.user_id)) AS revenue_per_customer,
       ROUND(100 * SUM(b.status = 'Cancelled') / COUNT(b.booking_id), 1) AS cancel_pct
FROM users u
JOIN bookings b ON b.user_id = u.user_id
GROUP BY u.channel
ORDER BY revenue_per_customer DESC;

-- Q13. Top 10 customers by net revenue (RANK)

WITH c AS (
  SELECT user_id, COUNT(*) AS bookings, SUM(net_revenue) AS rev
  FROM bookings GROUP BY user_id)
SELECT user_id, bookings, ROUND(rev) AS net_revenue,
       RANK() OVER (ORDER BY rev DESC) AS rnk
FROM c
ORDER BY rnk
LIMIT 10;

-- Q14. Signup cohort: how many came back for a 2nd booking

WITH c AS (
 SELECT u.user_id,
         CONCAT(YEAR(u.signup_date), '-Q', QUARTER(u.signup_date)) AS cohort,
         COUNT(b.booking_id) AS n
  FROM users u
  LEFT JOIN bookings b ON b.user_id = u.user_id AND b.status = 'Completed'
  GROUP BY u.user_id, cohort)
SELECT cohort,
       COUNT(*) AS signups,
       SUM(n >= 1) AS booked,
       SUM(n >= 2) AS repeat_customers,
       ROUND(100 * SUM(n >= 2) / COUNT(*), 1) AS repeat_pct
FROM c 
GROUP BY cohort
ORDER BY cohort;

-- Q15. Lead time vs cancellation

SELECT CASE WHEN lead_days <= 14 THEN '1. 0-14 days'
            WHEN lead_days <= 30 THEN '2. 15-30 days'
            WHEN lead_days <= 60 THEN '3. 31-60 days'
            ELSE '4. 61+ days' END AS lead_band,
       COUNT(*) AS bookings,
       ROUND(AVG(amount)) AS avg_ticket,
       ROUND(100 * SUM(status = 'Cancelled') / COUNT(*), 1) AS cancel_pct
FROM bookings
GROUP BY lead_band
ORDER BY lead_band;


-- Q16. EMI default rate by RFM segment

SELECT COALESCE(u.segment, 'No completed booking') AS segment,
       COUNT(DISTINCT e.user_id) AS emi_customers,
       ROUND(100 * AVG(e.is_defaulted), 1) AS default_pct
FROM emi_schedule e
JOIN users u ON u.user_id = e.user_id
GROUP BY segment
ORDER BY default_pct DESC;