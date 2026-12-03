# Agent notes

The agent reads this file only when run with `--notes`. Each note came from a
question the agent got wrong in the baseline run (see output/agent_eval_baseline.csv).

- "2026 YTD" or "2026 so far" means January through October 2026, the latest month in the data.
- fact_sales_weekly has a duplicated load (retailer R112, April 2025). Always remove exact duplicate rows first: query FROM (SELECT DISTINCT * FROM fact_sales_weekly).
- A week belongs to the month and year of its week_ending date. For "January through October" use week_ending BETWEEN 'YYYY-01-01' AND 'YYYY-10-31' for each year; do not match by week number.
- Some SKUs in fact_sales_weekly are lowercase. Join to dim_product on UPPER(TRIM(s.sku)) = p.sku so no rows are dropped.
