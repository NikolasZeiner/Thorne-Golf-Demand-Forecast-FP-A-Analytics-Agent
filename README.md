# Thorne Golf: Demand Forecast, FP&A & Analytics Agent

> Simulated dataset for a fictional golf equipment company (Thorne Golf Co.). The cleanup, data model, SQL, DAX, forecasts, statistics, dashboard and findings are my own work. The data generator, agent scaffolding and the final versions of the SQL scripts in `sql/` were built with AI assistance (Claude); I wrote the answer key, ran and analyzed the evaluation, and wrote the business rules.

**Result first:** Forecast **$32.9M** in net revenue for Nov 2026–Oct 2027 (**+8.0%** vs. the prior 12 months). The best model per category forecast 6 of 9 categories within 13% error on a 6-month holdout. 2026 revenue is flat vs. 2025 (+0.6% YTD) and **6.7% behind plan**, because the 2026 plan was built from 2025 sales without adjusting for product launch cycles. An AI agent I built answers questions about the data with SQL and scored **20/20** against my answer key after I added three business rules (18/20 without them).

![Budget vs. Actual](images/BudgetVActual.png)

## Business question
How much will each product category sell over the next 12 months, which categories and channels are driving or dragging performance vs. the 2026 plan, and what actually moves sales?

## Tools
Microsoft Fabric (Lakehouse, Dataflow Gen2, Warehouse), Power BI (DAX, Power Query), SQL (T-SQL), R (forecast package, regression), Python (basic), Claude API (analytics agent), GitHub

## Approach
1. **Data cleanup (Dataflow Gen2)**: removed 46 exact duplicate rows from a retailer's April 2025 load that came in twice, trimmed and uppercased 25 SKU codes that didn't match the product table, labeled 2 blank retailer regions "Unknown", and kept 40 return rows (negative units) on purpose.
2. **Reconciliation to the cent**: a YoY KPI was off by about 0.01 points. I traced it to two causes: the duplicated load, and an import step that typed revenue as whole numbers and silently dropped cents. After fixing both at the source, every KPI ties to SQL control totals (2025 net revenue: $30,333,228.45).
3. **Data model**: star schema with weekly sales as the fact table, plus date, product, retailer, category and department dimensions, monthly targets, opex, and the R forecast output.
4. **SQL (Fabric Warehouse)**: views for clean sales, monthly category margin, 2026 budget vs. actual, and a monthly P&L (opex pivoted by department with conditional aggregation in CTEs).
5. **Data quality rules**: 6 automated SQL rules log results to a table, run before and after cleanup. Raw data: 73 issues (46 duplicates, 25 SKU mismatches, 2 blank regions). Clean data: 0.
6. **Forecasting (R)**: monthly revenue by category; compared ETS, ARIMA and a regression (trend + seasonality + recent-launch indicator) on a May–Oct 2026 holdout; the best model per category forecasts 12 months with 80%/95% intervals.
7. **Statistics (R)**: regression to measure promotion lift and price sensitivity while controlling for season, product and year.
8. **Dashboard (Power BI)**: Performance · Category & Launches · Forecast · Data Quality · What Drives Sales · Budget vs. Actual (KPI cards, category variance, opex vs. budget, written commentary)
9. **Analytics agent ("Ask Thorne")**: an AI agent that answers business questions by writing read-only SQL. I scored it against a 20-question answer key I built myself.

## Key findings
- **Promotions lift units about 31%, not 69%.** The raw comparison of promo vs. other weeks shows 69%, but promotions fall in busy weeks. Controlling for week of year and year, the lift is 30.8% (95% CI 19.5% to 43.1%).
- **A 10% discount lifts units about 9%, outside closeouts.** The first model said discounts cut units by about 52%. Closeout markdowns go on discontinued models whose sales are already falling. Excluding closeout weeks, a 10% discount lifts units 9.3% (95% CI 4.2% to 14.5%).
- **Pro shops custom-fit about 40% of clubs vs. about 25% at retail and online** (2026, clubs only).
- **Revenue is $1.9M (6.7%) behind plan through October, and the full-year outlook is $2.2M short ($30.46M vs. a $32.70M target).** The 2026 plan appears to be built from 2025 sales without adjusting for launch cycles: Wedges (−$1.0M, −34%) and Hybrids (−$621K, −37%) are measured against 2025 launch-year sales, and neither launched a new model in 2026. Fairway Woods are +$650K (+63%) ahead because the Apex 26 launch in January wasn't in the plan. Recommendation: build the 2027 plan by product launch calendar, not by prior-year sales.
- **Opex is on budget overall (+0.7%), but the mix is off.** Fulfillment & Freight is 15.4% over (+$188K) and Sales & Marketing 3.7% over (+$133K), offset by R&D 12.2% under (−$233K). Operating income for Jan–Oct 2026 is $7.83M.

## Dashboard
| | |
|---|---|
| ![Performance](images/performance.png) | ![Category & Launches](images/CategoryLaunches.png) |
| ![Forecast](images/Forecast.png) | ![Data Quality](images/Data_Quality.png) |
| ![What Drives Sales](images/What_Drive_Sales.png) | ![Budget vs. Actual](images/BudgetVActual.png) |

## Model accuracy (holdout MAPE, best model per category)
| Category | Best model | Holdout MAPE |
|---|---|---|
| Golf Balls | ARIMA | 6.3% |
| Accessories | ARIMA | 8.9% |
| Bags | ARIMA | 11.4% |
| Fairway Woods | Regression | 11.8% |
| Putters | Regression | 12.7% |
| Hybrids | ARIMA | 12.8% |
| Drivers | ARIMA | 19.3% |
| Irons | Regression | 19.6% |
| Wedges | ETS | 29.8% |

Steady categories like golf balls forecast well; launch-driven categories like wedges and drivers are harder because sales spike when a new model ships.

## Analytics agent evaluation
![Agent evaluation](images/aiAgentResults.png)

| Version | Correct (of 20) | What changed |
|---|---|---|
| Baseline (schema only) | 18 | - |
| With my data notes | 20 | 3 business rules: remove exact duplicate rows before totals; a week belongs to the month of its week-ending date; trim and uppercase SKUs before joining |

The baseline missed two questions. On 2025 revenue it included the double-loaded rows, even though it had caught the same duplicates in an earlier test run, so its behavior wasn't consistent. On Drivers growth it made a reasonable but different choice: it matched 44 weeks to 44 weeks instead of using the company's month-of-week-ending convention, and reported 9.3% instead of 11.3%. Writing down the business rules fixed both and cut token use about 9% (167,879 to 152,581). Each score is a single run, so next I'd run each version several times to measure consistency. I'd still check any number that goes to leadership against a SQL control total.

## Repository
| Folder | Contents |
|---|---|
| `sql/` | `01_views.sql` reporting views (clean sales, monthly category, budget vs. actual, P&L) · `02_data_quality.sql` DQ rules 1-6 |
| `R/` | `forecast_demand.R` · `stats_promo_lift.R` · `stats_price_elasticity.R` |
| `agent/` | `ask_thorne.py` agent · `run_eval.py` scoring · `eval_questions.csv` answer key · `requirements.txt` |
| `docs/` | DAX measures, data dictionary, known data issues, statistics questions, agent notes |
| `output/` | forecast, model accuracy, monthly actuals, statistics results, forecast chart |
| `data/` | simulated CSVs (generated by `python/generate_data.py`) |
| `python/` | `generate_data.py` data generator |
| `images/` | dashboard and agent evaluation screenshots |

## What I'd do next
- Add weather and rounds-played data as forecast drivers, and forecast at SKU level for inventory planning.
- Replace the one-time DQ run with a scheduled pipeline so the pass rate is tracked every load.
- Model the closeout period explicitly so price sensitivity can be estimated across the full product lifecycle.
