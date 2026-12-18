-- 04_loan_to_deposit.sql
-- Question: how much does each bank lend for every dollar of resident
-- deposits it holds? A simple funding indicator.
--
-- Loan-to-deposit ratio = total resident loans and finance leases
--                         / total resident deposits.
-- Above 1 means the bank lends more than its resident deposits and relies on
-- other funding (wholesale borrowing, securitisation, offshore deposits).
-- NULLIF avoids dividing by zero for institutions with no resident deposits.

DROP VIEW IF EXISTS loan_to_deposit;

CREATE VIEW loan_to_deposit AS
WITH balances AS (
    SELECT
        f.month_end,
        f.abn,
        SUM(CASE WHEN m.measure_name = 'Total residents loans and finance leases' THEN f.amount_m END) AS loans_m,
        SUM(CASE WHEN m.measure_name = 'Total residents deposits'                 THEN f.amount_m END) AS deposits_m
    FROM fact_balance f
    JOIN dim_measure m USING (measure_id)
    WHERE m.measure_name IN ('Total residents loans and finance leases', 'Total residents deposits')
    GROUP BY f.month_end, f.abn
)
SELECT
    bal.month_end,
    bal.abn,
    b.bank_name,
    b.bank_group,
    bal.loans_m,
    bal.deposits_m,
    bal.loans_m / NULLIF(bal.deposits_m, 0) AS loan_to_deposit
FROM balances bal
JOIN dim_bank b USING (abn);
