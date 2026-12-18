-- 03_share_change_by_phase.sql
-- Question: in each rate phase, which banks gained or lost the most share
-- of each product, in percentage points?
--
-- Uses the views market_share (01) and rate_phases (02).
-- share_start_pct is measured at the end of the previous phase (for the first
-- phase: the first month of data), so the changes of all phases add up to the
-- change over the whole period.
-- A bank that is not reporting in a month counts as 0% share (for example a
-- new licence, or an institution that merged into another one).
-- These are changes that happened during each phase. They do not show that
-- the rate moves caused them.

DROP VIEW IF EXISTS share_change_by_phase;

CREATE VIEW share_change_by_phase AS
WITH phase AS (
    SELECT
        phase_id,
        phase,
        MIN(month_end) AS start_month,
        MAX(month_end) AS end_month,
        COUNT(*)       AS months
    FROM rate_phases
    GROUP BY phase_id, phase
),
phase_window AS (
    SELECT
        *,
        COALESCE(LAG(end_month) OVER (ORDER BY phase_id), start_month) AS base_month
    FROM phase
),
change AS (
    SELECT
        p.phase_id,
        p.phase,
        p.start_month,
        p.end_month,
        p.months,
        s.abn,
        s.bank_name,
        s.product,
        COALESCE(SUM(CASE WHEN s.month_end = p.base_month THEN s.share_pct END), 0) AS share_start_pct,
        COALESCE(SUM(CASE WHEN s.month_end = p.end_month  THEN s.share_pct END), 0) AS share_end_pct
    FROM phase_window p
    JOIN market_share s ON s.month_end IN (p.base_month, p.end_month)
    GROUP BY p.phase_id, p.phase, p.start_month, p.end_month, p.months,
             s.abn, s.bank_name, s.product
)
SELECT
    *,
    share_end_pct - share_start_pct AS change_pp,
    RANK() OVER (PARTITION BY phase_id, product ORDER BY share_end_pct - share_start_pct DESC) AS gain_rank,
    RANK() OVER (PARTITION BY phase_id, product ORDER BY share_end_pct - share_start_pct ASC)  AS loss_rank
FROM change;
