-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 07_series_coverage.sql — per-series coverage and quality flags
-- Source: analysis_series_coverage view (built by 00_series_setup.sql).
-- Output: data/analysis/series_coverage.csv
-- ============================================================================

SELECT market,
       commodity,
       dominant_variety,
       series_trading_days,
       first_date,
       last_date,
       dense_window_days,
       live_tail_rows,
       coverage_flag
FROM analysis_series_coverage
ORDER BY commodity, market;
