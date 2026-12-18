-- 02_rate_phases.sql
-- Question: in each month of the APRA data, was the RBA cutting, hiking or
-- holding the cash rate?
--
-- Rule (derived from rate_decision, no hard-coded dates):
--   * Find the last decision with a non-zero change on or before the month end.
--   * If that change was 6 months or more before the month end -> 'holding'.
--   * Otherwise the direction of that change -> 'cutting' (negative) or 'hiking' (positive).
-- A phase is a run of consecutive months with the same label; phase_id numbers
-- the runs in date order ("gaps and islands" method).

DROP VIEW IF EXISTS rate_phases;

CREATE VIEW rate_phases AS
WITH month_rate AS (
    SELECT
        d.month_end,
        -- Cash rate target in force at the month end
        (SELECT r.cash_rate_target FROM rate_decision r
          WHERE r.effective_date <= d.month_end
          ORDER BY r.effective_date DESC LIMIT 1) AS cash_rate_target,
        -- Date and size of the last real change (meetings with no change are skipped)
        (SELECT r.effective_date FROM rate_decision r
          WHERE r.effective_date <= d.month_end AND r.change_pp <> 0
          ORDER BY r.effective_date DESC LIMIT 1) AS last_change_date,
        (SELECT r.change_pp FROM rate_decision r
          WHERE r.effective_date <= d.month_end AND r.change_pp <> 0
          ORDER BY r.effective_date DESC LIMIT 1) AS last_change_pp
    FROM dim_date d
),
labelled AS (
    SELECT
        month_end,
        cash_rate_target,
        last_change_date,
        last_change_pp,
        CASE
            WHEN month_end >= date(last_change_date, '+6 months') THEN 'holding'
            WHEN last_change_pp < 0 THEN 'cutting'
            ELSE 'hiking'
        END AS phase
    FROM month_rate
),
flagged AS (
    -- 1 when the label differs from the month before, so a new phase starts here
    SELECT
        *,
        CASE WHEN phase = LAG(phase) OVER (ORDER BY month_end) THEN 0 ELSE 1 END AS new_phase
    FROM labelled
)
SELECT
    month_end,
    cash_rate_target,
    last_change_date,
    last_change_pp,
    phase,
    SUM(new_phase) OVER (ORDER BY month_end) AS phase_id  -- running count of phase starts
FROM flagged;
