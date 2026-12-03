/* =====================================================================
   Thorne Golf - reporting views (T-SQL for a Fabric Warehouse
   or the Lakehouse SQL analytics endpoint)

   Load the clean tables from your Dataflow Gen2 first. Table names
   below match the CSV names; change them if yours differ.

   Views 1-2 came with the starter kit; views 3-4 complete the set.
   Check totals against Power BI after creating them.
   ===================================================================== */

-- 1. Clean sales: one row per week x SKU x retailer, with category and channel
CREATE VIEW dbo.vw_sales_clean AS
SELECT
    s.week_ending,
    DATEFROMPARTS(YEAR(s.week_ending), MONTH(s.week_ending), 1) AS month_start,
    UPPER(TRIM(s.sku))                                    AS sku,
    p.category,
    p.model_family,
    s.retailer_id,
    r.channel,
    COALESCE(NULLIF(r.region, ''), 'Unknown')             AS region,
    CASE WHEN s.units > 0 THEN s.units ELSE 0 END         AS units_sold,
    CASE WHEN s.units < 0 THEN -s.units ELSE 0 END        AS units_returned,
    s.gross_revenue,
    s.discount_amount,
    s.net_revenue,
    s.cogs,
    s.custom_fit_units
FROM (SELECT DISTINCT * FROM dbo.fact_sales_weekly) AS s          -- removes the duplicated load
JOIN dbo.dim_product  AS p ON p.sku = UPPER(TRIM(s.sku))
JOIN dbo.dim_retailer AS r ON r.retailer_id = s.retailer_id;
GO

-- 2. Monthly category summary with gross margin
CREATE VIEW dbo.vw_monthly_category AS
SELECT
    month_start,
    category,
    SUM(units_sold)                     AS units_sold,
    SUM(net_revenue)                    AS net_revenue,
    SUM(net_revenue) - SUM(cogs)        AS gross_margin,
    CAST((SUM(net_revenue) - SUM(cogs)) / NULLIF(SUM(net_revenue), 0) AS DECIMAL(6,4)) AS gross_margin_pct
FROM dbo.vw_sales_clean
GROUP BY month_start, category;
GO

-- 3. 2026 budget vs. actual by month and category
--    LEFT JOIN from targets so months with no sales yet (Nov-Dec) still appear
CREATE VIEW dbo.vw_budget_vs_actual_2026 AS
SELECT
    t.month_start,
    t.category,
    COALESCE(a.net_revenue, 0)                                   AS actual_net_revenue,
    t.target_net_revenue,
    COALESCE(a.net_revenue, 0) - t.target_net_revenue            AS variance,
    CAST((COALESCE(a.net_revenue, 0) - t.target_net_revenue)
         / NULLIF(t.target_net_revenue, 0) AS DECIMAL(8,4))      AS variance_pct
FROM dbo.fact_targets_monthly_2026 AS t
LEFT JOIN dbo.vw_monthly_category AS a
       ON a.month_start = t.month_start
      AND a.category    = t.category;
GO

-- 4. Monthly P&L: revenue, COGS, gross margin, opex by department, operating income
CREATE VIEW dbo.vw_pnl_monthly AS
WITH sales AS (
    SELECT month_start,
           SUM(net_revenue) AS net_revenue,
           SUM(cogs)        AS cogs
    FROM dbo.vw_sales_clean
    GROUP BY month_start
),
opex AS (
    SELECT month_start,
           SUM(CASE WHEN department = 'Sales & Marketing'       THEN actual_opex ELSE 0 END) AS sales_marketing,
           SUM(CASE WHEN department = 'Research & Development'  THEN actual_opex ELSE 0 END) AS research_development,
           SUM(CASE WHEN department = 'General & Administrative' THEN actual_opex ELSE 0 END) AS general_admin,
           SUM(CASE WHEN department = 'Fulfillment & Freight'   THEN actual_opex ELSE 0 END) AS fulfillment_freight,
           SUM(actual_opex)                                                                  AS total_opex
    FROM dbo.fact_opex_monthly
    GROUP BY month_start
)
SELECT
    s.month_start,
    s.net_revenue,
    s.cogs,
    s.net_revenue - s.cogs                                         AS gross_margin,
    o.sales_marketing,
    o.research_development,
    o.general_admin,
    o.fulfillment_freight,
    o.total_opex,
    s.net_revenue - s.cogs - o.total_opex                          AS operating_income,
    CAST((s.net_revenue - s.cogs - o.total_opex)
         / NULLIF(s.net_revenue, 0) AS DECIMAL(8,4))               AS operating_margin_pct
FROM sales AS s
JOIN opex  AS o ON o.month_start = s.month_start;
GO
