/* =====================================================================
   Thorne Golf - automated data quality checks

   Each rule returns: check_date, rule_id, rule_name, table_name,
   records_checked, records_failed. Results append to dq_results so you
   can chart the pass rate over time in Power BI.

   Rules 1-2 came with the starter kit; rules 3-6 complete the set.
   ===================================================================== */

CREATE TABLE dbo.dq_results (
    check_date      DATE,
    rule_id         VARCHAR(10),
    rule_name       VARCHAR(100),
    table_name      VARCHAR(50),
    records_checked INT,
    records_failed  INT
);
GO

-- Rule 1: exact duplicate rows in the raw sales table
INSERT INTO dbo.dq_results
SELECT CAST(GETDATE() AS DATE), 'DQ-01', 'Duplicate sales rows', 'fact_sales_weekly',
       (SELECT COUNT(*) FROM dbo.fact_sales_weekly),
       (SELECT COUNT(*) FROM dbo.fact_sales_weekly) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM dbo.fact_sales_weekly) d);

-- Rule 2: sales rows whose SKU does not match the product table exactly
INSERT INTO dbo.dq_results
SELECT CAST(GETDATE() AS DATE), 'DQ-02', 'SKU not found in dim_product (exact match)', 'fact_sales_weekly',
       COUNT(*),
       SUM(CASE WHEN p.sku IS NULL THEN 1 ELSE 0 END)
FROM dbo.fact_sales_weekly s
LEFT JOIN dbo.dim_product p ON p.sku = s.sku;
GO

-- Rule 3: retailers with a blank or NULL region
INSERT INTO dbo.dq_results
SELECT CAST(GETDATE() AS DATE), 'DQ-03', 'Retailer region blank or NULL', 'dim_retailer',
       COUNT(*),
       SUM(CASE WHEN r.region IS NULL OR LTRIM(RTRIM(r.region)) = '' THEN 1 ELSE 0 END)
FROM dbo.dim_retailer r;

-- Rule 4: net revenue does not equal gross revenue minus discount (0.01 tolerance)
INSERT INTO dbo.dq_results
SELECT CAST(GETDATE() AS DATE), 'DQ-04', 'Net revenue <> gross - discount', 'fact_sales_weekly',
       COUNT(*),
       SUM(CASE WHEN ABS(s.net_revenue - (s.gross_revenue - s.discount_amount)) > 0.01 THEN 1 ELSE 0 END)
FROM dbo.fact_sales_weekly s;

-- Rule 5: custom-fit units greater than units sold
INSERT INTO dbo.dq_results
SELECT CAST(GETDATE() AS DATE), 'DQ-05', 'Custom-fit units exceed units sold', 'fact_sales_weekly',
       COUNT(*),
       SUM(CASE WHEN s.custom_fit_units > CASE WHEN s.units > 0 THEN s.units ELSE 0 END THEN 1 ELSE 0 END)   -- returns (negative units) count as 0 sold
FROM dbo.fact_sales_weekly s;

-- Rule 6: sales for a SKU before its launch date
INSERT INTO dbo.dq_results
SELECT CAST(GETDATE() AS DATE), 'DQ-06', 'Sales before SKU launch date', 'fact_sales_weekly',
       COUNT(*),
       SUM(CASE WHEN s.week_ending < p.launch_date THEN 1 ELSE 0 END)
FROM dbo.fact_sales_weekly s
JOIN dbo.dim_product p ON p.sku = UPPER(TRIM(s.sku));
GO

/* Power BI page: pass rate by rule = 1 - records_failed / records_checked,
   plus a trend by check_date. Run again after the Dataflow cleanup to show before/after. */
