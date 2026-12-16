-- =====================================================================
-- CivicInsight relational schema (SQLite)
-- All case data is SYNTHETIC. Ward codes come from the verified ONS
-- Wards (December 2025) reference for Manchester (E08000003).
--
-- Design: a star schema.
--   fact_cases   one row per accepted case (the grain of the analysis)
--   dim_date     one row per calendar day; joined twice (received, closed)
--   dim_service  one row per service
--   dim_ward     one row per official ward
-- Supporting data-quality tables keep the raw extract, quarantine reasons
-- and correction logs so every number can be traced back to its source.
--
-- The database is rebuilt from scratch on every run, so repeated runs
-- cannot duplicate data.
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- Dimensions
-- ---------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key       INTEGER PRIMARY KEY,                  -- yyyymmdd, e.g. 20250131
    full_date      TEXT    NOT NULL UNIQUE CHECK (full_date = date(full_date)),
    year           INTEGER NOT NULL,
    quarter        INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    quarter_label  TEXT    NOT NULL,                     -- e.g. 2025-Q1
    month_number   INTEGER NOT NULL CHECK (month_number BETWEEN 1 AND 12),
    month_name     TEXT    NOT NULL,                     -- e.g. January
    month_label    TEXT    NOT NULL,                     -- e.g. 2025-01 (sorts correctly)
    month_start    TEXT    NOT NULL,
    month_end      TEXT    NOT NULL,
    iso_week       INTEGER NOT NULL,
    day_of_week    INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),  -- 1 = Monday
    day_name       TEXT    NOT NULL,
    is_weekend     INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_service (
    service_code      TEXT PRIMARY KEY,                  -- e.g. HSG
    service_category  TEXT NOT NULL UNIQUE               -- e.g. Housing Compliance and Enforcement
);

CREATE TABLE dim_ward (
    ward_code         TEXT PRIMARY KEY CHECK (length(ward_code) = 9),   -- ONS GSS code, e.g. E05011368
    ward_name         TEXT NOT NULL,
    lad_code          TEXT NOT NULL,
    lad_name          TEXT NOT NULL,
    bng_easting       INTEGER,
    bng_northing      INTEGER,
    latitude          REAL,
    longitude         REAL,
    boundary_vintage  TEXT NOT NULL
);

-- ---------------------------------------------------------------------
-- Fact
-- ---------------------------------------------------------------------
CREATE TABLE fact_cases (
    -- STRICT (below) makes SQLite reject values of the wrong type, e.g. '1.5' or 'bad' in an
    -- INTEGER column. Without it, SQLite's flexible typing would store them (Codex CX-01).
    -- "x IS date(x)" is used rather than "x = date(x)": date() returns NULL for an invalid date,
    -- and a CHECK that evaluates to NULL passes, whereas IS gives a plain false.
    case_id            TEXT    NOT NULL PRIMARY KEY
                               CHECK (case_id GLOB 'CI25-[0-9][0-9][0-9][0-9][0-9][0-9]'),
    source_row         INTEGER NOT NULL UNIQUE REFERENCES stg_cases_raw(source_row),
    received_date      TEXT    NOT NULL CHECK (received_date IS date(received_date)),
    received_date_key  INTEGER NOT NULL REFERENCES dim_date(date_key),
    closed_date        TEXT    CHECK (closed_date IS date(closed_date)),
    closed_date_key    INTEGER REFERENCES dim_date(date_key),
    service_code       TEXT    NOT NULL REFERENCES dim_service(service_code),
    case_type          TEXT    NOT NULL,
    ward_code          TEXT    NOT NULL REFERENCES dim_ward(ward_code),
    priority           TEXT    NOT NULL CHECK (priority IN ('High', 'Medium', 'Low')),
    case_status        TEXT    NOT NULL CHECK (case_status IN ('Open', 'In progress', 'Closed')),
    intervention_type  TEXT    NOT NULL CHECK (intervention_type IN (
                           'Awaiting assessment', 'No action required', 'Advice', 'Warning letter',
                           'Inspection', 'Formal notice', 'Fixed penalty notice', 'Prosecution referral')),
    outcome            TEXT    NOT NULL CHECK (outcome IN (
                           'Pending', 'Compliance achieved', 'No breach found',
                           'Enforcement action completed', 'Closed without resolution')),
    target_days        INTEGER NOT NULL CHECK (target_days > 0),
    resolution_days    INTEGER,
    within_target      INTEGER,
    -- Lifecycle rules enforced by the database itself:
    CHECK (closed_date IS NULL OR closed_date >= received_date),
    CHECK ((case_status = 'Closed') = (closed_date IS NOT NULL)),
    CHECK ((case_status = 'Closed') = (outcome <> 'Pending')),
    -- Date keys must describe the same day as the dates they stand for:
    CHECK (received_date_key IS CAST(strftime('%Y%m%d', received_date) AS INTEGER)),
    CHECK (closed_date_key IS CAST(strftime('%Y%m%d', closed_date) AS INTEGER)),
    -- Stored derived values must agree with the dates and target they come from:
    CHECK (resolution_days IS CAST(julianday(closed_date) - julianday(received_date) AS INTEGER)),
    CHECK (within_target IS CASE WHEN closed_date IS NULL THEN NULL
                                 WHEN resolution_days <= target_days THEN 1 ELSE 0 END)
) STRICT;

-- A few indexes on the columns used most for filtering and joining.
CREATE INDEX ix_fact_received_date ON fact_cases (received_date);
CREATE INDEX ix_fact_closed_date   ON fact_cases (closed_date);
CREATE INDEX ix_fact_service       ON fact_cases (service_code);
CREATE INDEX ix_fact_ward          ON fact_cases (ward_code);

-- ---------------------------------------------------------------------
-- Staging and data-quality tables
-- ---------------------------------------------------------------------
-- The raw extract exactly as received (all text), for source reconciliation
-- and completeness checks.
CREATE TABLE stg_cases_raw (
    source_row         INTEGER PRIMARY KEY,
    case_id            TEXT, received_date TEXT, closed_date TEXT,
    service_category   TEXT, case_type TEXT, ward_code TEXT, priority TEXT,
    case_status        TEXT, intervention_type TEXT, outcome TEXT, target_days TEXT
);

CREATE TABLE dq_rule_catalogue (
    rule_id      TEXT PRIMARY KEY,
    rule_name    TEXT NOT NULL UNIQUE,
    description  TEXT NOT NULL
);

CREATE TABLE dq_quarantine (
    source_row        INTEGER PRIMARY KEY REFERENCES stg_cases_raw(source_row),
    case_id           TEXT,
    primary_rule_id   TEXT NOT NULL REFERENCES dq_rule_catalogue(rule_id),
    failed_rule_ids   TEXT NOT NULL
);

CREATE TABLE dq_rule_failures (
    failure_id  INTEGER PRIMARY KEY,
    source_row  INTEGER NOT NULL REFERENCES dq_quarantine(source_row),
    case_id     TEXT,
    rule_id     TEXT NOT NULL REFERENCES dq_rule_catalogue(rule_id),
    field       TEXT NOT NULL,
    value       TEXT
);

CREATE TABLE dq_corrections (
    correction_id    INTEGER PRIMARY KEY,
    source_row       INTEGER NOT NULL REFERENCES stg_cases_raw(source_row),
    case_id          TEXT,
    field            TEXT NOT NULL,
    original_value   TEXT,
    corrected_value  TEXT,
    correction       TEXT NOT NULL
);

CREATE TABLE dq_duplicates_removed (
    source_row  INTEGER PRIMARY KEY REFERENCES stg_cases_raw(source_row),
    case_id     TEXT NOT NULL
);

CREATE TABLE etl_stage_counts (
    stage_order  INTEGER PRIMARY KEY,
    stage        TEXT    NOT NULL UNIQUE,
    records      INTEGER NOT NULL CHECK (records >= 0),
    description  TEXT    NOT NULL
);

-- Quarantined records with their original raw values, for investigation.
CREATE VIEW vw_quarantine_detail AS
SELECT q.source_row, q.primary_rule_id, c.rule_name AS primary_rule_name, q.failed_rule_ids,
       r.case_id, r.received_date, r.closed_date, r.service_category, r.case_type, r.ward_code,
       r.priority, r.case_status, r.intervention_type, r.outcome, r.target_days
FROM dq_quarantine q
JOIN stg_cases_raw r ON r.source_row = q.source_row
JOIN dq_rule_catalogue c ON c.rule_id = q.primary_rule_id;
