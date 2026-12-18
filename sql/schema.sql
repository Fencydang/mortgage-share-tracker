-- schema.sql
-- Star schema for the Mortgage Share Tracker (SQLite).
--
-- One fact table (fact_balance) holds every balance-sheet number from
-- APRA MADIS Table 1 in long form: one row per bank x month x measure.
-- Three dimension tables describe the bank, the month and the measure.
-- rate_decision holds the RBA cash rate decisions, joined by date.
--
-- Dates are stored as TEXT in ISO format (YYYY-MM-DD), because SQLite has
-- no date type and ISO text sorts in date order.
-- Amounts are in AUD million, as published by APRA.

-- Drop old tables first, so the build script can be run again from scratch.
-- The fact table goes first because it refers to the others.
DROP TABLE IF EXISTS fact_balance;
DROP TABLE IF EXISTS dim_bank;
DROP TABLE IF EXISTS dim_measure;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS rate_decision;

-- One row per institution. ABN is the key, not the name, because
-- 9 institutions changed name during the period.
CREATE TABLE dim_bank (
    abn         TEXT PRIMARY KEY CHECK (length(abn) = 11),  -- an identifier, not a number
    bank_name   TEXT NOT NULL,                              -- latest name reported
    bank_group  TEXT NOT NULL CHECK (bank_group IN ('Major', 'Non-major')),
    first_month TEXT NOT NULL,                              -- first month it reported
    last_month  TEXT NOT NULL                               -- last month it reported
);

-- One row per balance-sheet measure (27 in Table 1).
CREATE TABLE dim_measure (
    measure_id   INTEGER PRIMARY KEY,
    measure_name TEXT NOT NULL UNIQUE,                      -- column name in APRA Table 1
    category     TEXT NOT NULL CHECK (category IN ('loan', 'deposit', 'other'))
);

-- One row per month end in the APRA data.
CREATE TABLE dim_date (
    month_end TEXT PRIMARY KEY,                             -- e.g. 2026-10-31
    year      INTEGER NOT NULL,
    month     INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    fin_year  INTEGER NOT NULL                              -- Australian financial year, named by
                                                            -- the year it ends: Jul 2025 to Jun 2026 = 2026
);

-- One row per bank x month x measure. Blank cells in APRA are left out,
-- not stored as 0: blank means "not reported", 0 means "reported as zero".
CREATE TABLE fact_balance (
    month_end  TEXT    NOT NULL REFERENCES dim_date (month_end),
    abn        TEXT    NOT NULL REFERENCES dim_bank (abn),
    measure_id INTEGER NOT NULL REFERENCES dim_measure (measure_id),
    amount_m   REAL    NOT NULL,                            -- AUD million
    PRIMARY KEY (month_end, abn, measure_id)                -- blocks duplicate rows
);

-- One row per RBA decision, including meetings with no change.
-- Early 1990s values published as ranges (e.g. "17.00 to 17.50") are
-- stored as the midpoint; see docs/methodology.md.
CREATE TABLE rate_decision (
    effective_date   TEXT PRIMARY KEY,                      -- e.g. 2026-11-04
    change_pp        REAL NOT NULL,                         -- change in percentage points
    cash_rate_target REAL NOT NULL                          -- cash rate target after the decision, %
);
