-- 01_market_share.sql
-- Question: each month, what share of ADI housing loans (owner-occupied,
-- investment, total) and of household deposits does each bank hold?
--
-- Share = bank balance / sum of all banks reporting that month.
-- The system total is a window function, so it is always computed over the
-- institutions that reported in that month (institutions enter and exit).
-- Scope: domestic books of ADIs only. This is "share of ADI housing loans",
-- not "share of the mortgage market" (non-bank lenders are not included).

DROP VIEW IF EXISTS market_share;

CREATE VIEW market_share AS
WITH product_balance AS (
    -- The three products that are single APRA measures
    SELECT
        f.month_end,
        f.abn,
        CASE m.measure_name
            WHEN 'Loans to households: Housing: Owner-occupied' THEN 'owner_occupied'
            WHEN 'Loans to households: Housing: Investment'     THEN 'investment'
            WHEN 'Deposits by households'                       THEN 'household_deposits'
        END AS product,
        f.amount_m
    FROM fact_balance f
    JOIN dim_measure m USING (measure_id)
    WHERE m.measure_name IN ('Loans to households: Housing: Owner-occupied',
                             'Loans to households: Housing: Investment',
                             'Deposits by households')

    UNION ALL

    -- Total housing = owner-occupied + investment
    SELECT f.month_end, f.abn, 'housing_total', SUM(f.amount_m)
    FROM fact_balance f
    JOIN dim_measure m USING (measure_id)
    WHERE m.measure_name IN ('Loans to households: Housing: Owner-occupied',
                             'Loans to households: Housing: Investment')
    GROUP BY f.month_end, f.abn
)
SELECT
    p.month_end,
    p.abn,
    b.bank_name,
    b.bank_group,
    p.product,
    p.amount_m,
    SUM(p.amount_m) OVER (PARTITION BY p.month_end, p.product)                   AS system_m,
    100.0 * p.amount_m / SUM(p.amount_m) OVER (PARTITION BY p.month_end, p.product) AS share_pct
FROM product_balance p
JOIN dim_bank b USING (abn);
