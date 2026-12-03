# Data dictionary - Thorne Golf Co. (fictional)

All data is simulated with a fixed seed (python/generate_data.py). Weekly sell-in sales from Jan 2023 to Oct 2026.

| File | Grain | Key columns |
|---|---|---|
| fact_sales_weekly.csv | week x SKU x retailer | week_ending (Saturday), sku, retailer_id, units, gross_revenue, discount_amount, net_revenue, cogs, custom_fit_units |
| dim_product.csv | one row per SKU | sku, product_name, category, model_family, launch_date, discontinued_date, msrp, unit_cost |
| dim_retailer.csv | one row per account | retailer_id, retailer_name, channel (Green Grass / Off-Course Retail / Online), region |
| dim_date.csv | one row per day, 2023-2027 | date, year, quarter, month_num, month_name, year_month, week_ending, season |
| fact_targets_monthly_2026.csv | month x category | month_start, category, target_net_revenue |
| product_launches.csv | one row per launch since 2023 | sku, model_family, category, launch_date |
| planned_launches_2027.csv | planned launches | model_family, category, planned_launch_date |
| promo_calendar.csv | one row per promotion week | week_ending, promo_name, extra_discount_pct |
| fact_opex_monthly.csv | month x department, Jan 2023 - Oct 2026 | month_start, department, actual_opex |
| fact_opex_budget_2026.csv | month x department, 2026 | month_start, department, budget_opex |

SQL (sql/): 01_views.sql, 02_data_quality.sql

R outputs (output/): monthly_actuals_by_category.csv, model_accuracy.csv, forecast_by_category.csv, forecast_chart.png

## Known data issues (clean these in Power Query)
See known_data_issues.txt. Document how you handled each one in your README.
