# Module 3 - Statistical deep dives

Answer four business questions with statistics. Question 1 is worked for you in `R/stats_promo_lift.R`;
do questions 2-4 yourself. For each one, write the answer in one sentence with a number, the method,
and one caveat. Put all four on a "What drives sales" dashboard page and in the README.

| # | Business question | Suggested method | Data |
|---|---|---|---|
| 1 | Did the Memorial Day and Black Friday promotions actually raise sales, after accounting for season? (worked example) | Regression: log(units) ~ promo + week of year + year | fact_sales_weekly, promo_calendar |
| 2 | How price-sensitive are customers? If we discount 10%, how many more units do we sell? | Regression of log(units) on discount % with SKU and month controls (price elasticity) | fact_sales_weekly (discount_amount / gross_revenue) |
| 3 | Do pro shops (green grass) produce a higher custom-fitting rate than retail and online? | Two-proportion test or chi-square on custom_fit_units vs. units by channel | fact_sales_weekly, dim_retailer |
| 4 | Does the selling season peak at different times by region? | Share of annual units by month per region; ANOVA or chi-square on the Mar-Jun share; chart peak month by region | fact_sales_weekly, dim_retailer, dim_date |

**Follow-up for question 1:** units went up, but did net revenue and gross margin? A promotion that lifts units 30% at 15% off may or may not pay for itself. Answer it.

**Interview angle:** the naive comparison in question 1 shows promo weeks selling far more than other weeks, but most of that gap is just season. Explaining why you controlled for season is exactly the kind of statistical judgment PING's posting asks for.
