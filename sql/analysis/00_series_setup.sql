-- ============================================================================
-- MandiSense — Phase 2 analysis layer
-- 00_series_setup.sql — canonical daily series + coverage views
-- ============================================================================
-- WHY THIS FILE EXISTS
-- Phase 1's `prices_trend` view picks ONE global dominant variety per
-- commodity (e.g. Onion -> 'Onion'). That variety is NOT the dominant one
-- in every mandi: Khandwa reports Onion mostly as variety 'Local' (307
-- trading days) vs 'Onion' (28 days); Indore Maize is mostly 'Deshi Red'
-- (131 days) vs 'Local' (99 days). Using the global choice would silently
-- throw away most of the Khandwa Onion series.
--
-- So the analysis layer builds its own canonical daily series from
-- `prices_faq` (FAQ grade only, per the quality report): for each
-- (market, commodity), the FAQ variety with the most trading days.
-- One row per (market, commodity, date). Modal price only — the 2 rows
-- where the source published min_price = 0 are stored as NULL min in the
-- warehouse (see data_quality_report.md §6) and do not affect modal-based
-- analysis.
--
-- DENSE WINDOW: history is dense 2025-01-01 -> 2026-04-20 (433 trading
-- dates). After that only a sparse live tail exists (Sep-Dec 2026, ~110
-- rows). Trend / volatility / best-window analysis uses the dense window
-- only (`is_dense_window = 1`); live-tail rows are kept for "latest price"
-- lookups with their exact dates, never mixed into moving averages.
-- ============================================================================

DROP VIEW IF EXISTS analysis_daily_series;
CREATE VIEW analysis_daily_series AS
WITH faq AS (
    SELECT market, commodity, variety, date,
           min_price, max_price, modal_price
    FROM prices_faq
),
variety_rank AS (
    SELECT market, commodity, variety,
           COUNT(DISTINCT date) AS days,
           ROW_NUMBER() OVER (
               PARTITION BY market, commodity
               ORDER BY COUNT(DISTINCT date) DESC, COUNT(*) DESC, variety ASC
           ) AS rn
    FROM faq
    GROUP BY market, commodity, variety
),
dominant AS (
    SELECT market, commodity, variety, days AS series_trading_days
    FROM variety_rank
    WHERE rn = 1
)
SELECT f.market,
       f.commodity,
       d.variety AS dominant_variety,
       f.date,
       f.min_price,
       f.max_price,
       f.modal_price,
       d.series_trading_days,
       CASE WHEN f.date <= '2026-04-20' THEN 1 ELSE 0 END AS is_dense_window
FROM faq f
JOIN dominant d
  ON d.market = f.market
 AND d.commodity = f.commodity
 AND d.variety = f.variety;

DROP VIEW IF EXISTS analysis_series_coverage;
CREATE VIEW analysis_series_coverage AS
SELECT market,
       commodity,
       dominant_variety,
       series_trading_days,
       MIN(date) AS first_date,
       MAX(date) AS last_date,
       SUM(is_dense_window) AS dense_window_days,
       COUNT(*) - SUM(is_dense_window) AS live_tail_rows,
       CASE
           WHEN series_trading_days >= 200 THEN 'strong'
           WHEN series_trading_days >= 100 THEN 'moderate'
           WHEN series_trading_days >= 50  THEN 'thin - use with caveat'
           ELSE 'very thin - exclude from headline claims'
       END AS coverage_flag
FROM analysis_daily_series
GROUP BY market, commodity, dominant_variety, series_trading_days;
