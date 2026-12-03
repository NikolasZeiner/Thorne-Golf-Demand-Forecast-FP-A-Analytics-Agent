# Starter DAX measures

Create these in a measure table (Home > Enter data > name it `_Measures`, then delete its column).
Build them one at a time and check each against a quick Excel or SQL total before moving on.

Table names assume you loaded the files with these names:
`fact_sales_weekly`, `dim_date`, `dim_product`, `dim_retailer`, `dim_category`,
`fact_targets_monthly_2026`, `forecast_by_category`, `model_accuracy`.

## Model setup (do this first)

- Mark `dim_date` as the date table (Table tools > Mark as date table > `date`).
- Create `dim_category` in Power Query: reference `dim_product`, keep `category`, remove duplicates.
- Relationships (one-to-many, single direction):
  - `dim_date[date]` -> `fact_sales_weekly[week_ending]`
  - `dim_date[date]` -> `fact_targets_monthly_2026[month_start]`
  - `dim_date[date]` -> `forecast_by_category[month]`
  - `dim_product[sku]` -> `fact_sales_weekly[sku]`
  - `dim_retailer[retailer_id]` -> `fact_sales_weekly[retailer_id]`
  - `dim_category[category]` -> `dim_product[category]`, `fact_targets_monthly_2026[category]`, `forecast_by_category[category]`

## Core sales

```DAX
Net Revenue = SUM ( fact_sales_weekly[net_revenue] )

Gross Revenue = SUM ( fact_sales_weekly[gross_revenue] )

Discount Amount = SUM ( fact_sales_weekly[discount_amount] )

Discount % = DIVIDE ( [Discount Amount], [Gross Revenue] )

Units Sold =
CALCULATE ( SUM ( fact_sales_weekly[units] ), fact_sales_weekly[units] > 0 )

Units Returned =
- CALCULATE ( SUM ( fact_sales_weekly[units] ), fact_sales_weekly[units] < 0 )

Return Rate % = DIVIDE ( [Units Returned], [Units Sold] )

Gross Margin = [Net Revenue] - SUM ( fact_sales_weekly[cogs] )

Gross Margin % = DIVIDE ( [Gross Margin], [Net Revenue] )

Avg Selling Price = DIVIDE ( [Net Revenue], [Units Sold] )

Custom Fit % =
DIVIDE ( SUM ( fact_sales_weekly[custom_fit_units] ), [Units Sold] )
```

## Time intelligence (needs the marked date table)

```DAX
Net Revenue YTD = TOTALYTD ( [Net Revenue], dim_date[date] )

Net Revenue PY =
CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( dim_date[date] ) )

Net Revenue PY YTD =
CALCULATE ( [Net Revenue YTD], SAMEPERIODLASTYEAR ( dim_date[date] ) )

YoY % = DIVIDE ( [Net Revenue] - [Net Revenue PY], [Net Revenue PY] )

YTD YoY % = DIVIDE ( [Net Revenue YTD] - [Net Revenue PY YTD], [Net Revenue PY YTD] )

Net Revenue Rolling 3M =
CALCULATE (
    [Net Revenue],
    DATESINPERIOD ( dim_date[date], MAX ( dim_date[date] ), -3, MONTH )
)
```

## Share and ranking

```DAX
Category Share % =
DIVIDE ( [Net Revenue], CALCULATE ( [Net Revenue], ALL ( dim_category ) ) )

Channel Share % =
DIVIDE ( [Net Revenue], CALCULATE ( [Net Revenue], ALL ( dim_retailer[channel] ) ) )

Retailer Rank =
RANKX ( ALL ( dim_retailer[retailer_name] ), [Net Revenue], , DESC, DENSE )
```

## Budget (FY2026 targets)

```DAX
Target = SUM ( fact_targets_monthly_2026[target_net_revenue] )

Variance to Target = [Net Revenue] - [Target]

Variance to Target % = DIVIDE ( [Variance to Target], [Target] )
```

## Forecast (from R)

```DAX
Forecast = SUM ( forecast_by_category[forecast] )
Forecast Low 80 = SUM ( forecast_by_category[lo80] )
Forecast High 80 = SUM ( forecast_by_category[hi80] )

Actual or Forecast =
VAR a = [Net Revenue]
RETURN IF ( ISBLANK ( a ), [Forecast], a )

Best Model MAPE % =
CALCULATE (
    AVERAGE ( model_accuracy[holdout_mape] ),
    model_accuracy[is_best] = TRUE ()
) / 100
```

## Practice prompts (do these yourself)

1. A measure for net revenue from models launched in the last 12 months of the selected date.
2. A measure that returns the top 5 retailers' combined share of revenue.
3. Week-over-week change in units with `DATEADD`.
4. A dynamic title: "Net revenue YTD: $X, up Y% vs last year".

## FP&A layer (module 5)

Load `fact_opex_monthly` and `fact_opex_budget_2026`, relate both `month_start` columns to `dim_date[date]`,
and create a small `dim_department` table (unique departments) related to both.

```DAX
COGS = SUM ( fact_sales_weekly[cogs] )

Total Opex = SUM ( fact_opex_monthly[actual_opex] )

Opex Budget = SUM ( fact_opex_budget_2026[budget_opex] )

Opex Variance = [Total Opex] - [Opex Budget]          -- positive = overspend

Operating Income = [Gross Margin] - [Total Opex]

Operating Margin % = DIVIDE ( [Operating Income], [Net Revenue] )

Budget Operating Income =
[Target] - [Target] * ( 1 - CALCULATE ( [Gross Margin %], SAMEPERIODLASTYEAR ( dim_date[date] ) ) ) - [Opex Budget]
-- simple approach: budgeted revenue at last year's margin rate, less budgeted opex. Explain your assumption.
```

### Full-year outlook (actuals + forecast)

The 2026 actuals run through October. The full-year outlook uses actuals where they exist and the R forecast
for November and December.

```DAX
Revenue Outlook FY =
VAR yr = MAX ( dim_date[year] )
RETURN
SUMX (
    FILTER ( ALL ( dim_date[year_month] ), LEFT ( dim_date[year_month], 4 ) = FORMAT ( yr, "0" ) ),
    VAR a = CALCULATE ( [Net Revenue] )
    RETURN IF ( ISBLANK ( a ), CALCULATE ( [Forecast] ), a )
)

Outlook vs Target = [Revenue Outlook FY] - CALCULATE ( [Target], ALL ( dim_date ), dim_date[year] = 2026 )
```

### Variance commentary page

Build a page that answers "where are we vs. the 2026 plan, and why?" with:
- A bridge or table: target revenue -> actual by category, largest variances first.
- Opex by department vs. budget.
- A text box with three bullets explaining the drivers (for example, launch timing, freight costs, open roles).
  Write the bullets yourself from what the data shows.
