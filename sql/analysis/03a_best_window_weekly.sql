-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 03a_best_window_weekly.sql — best-selling weeks per crop
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity)
-- Window: DENSE window only (2025-01-01 -> 2026-04-20), pooled across all
-- 7 mandis. Week = strftime('%W') (Monday-first, 00 = days before the
-- first Monday of the year). n_years shows the imbalance: weeks 00-16
-- have 2025 + 2026 data, weeks 17-53 have 2025 only (2026 history ends
-- 2026-04-20). Rank by avg_modal DESC within each crop.
-- Thin series contribute few rows and are listed in the coverage file;
-- the pooled weekly average is dominated by the strong series.
-- Output: data/analysis/best_window_weekly.csv
-- ============================================================================

SELECT commodity,
       CAST(strftime('%W', date) AS INTEGER) AS week_no,
       COUNT(*) AS n_obs,
       COUNT(DISTINCT market) AS n_mandis,
       COUNT(DISTINCT strftime('%Y', date)) AS n_years,
       ROUND(AVG(modal_price), 0) AS avg_modal,
       ROUND(MIN(modal_price), 0) AS min_modal,
       ROUND(MAX(modal_price), 0) AS max_modal
FROM analysis_daily_series
WHERE is_dense_window = 1
GROUP BY commodity, week_no
ORDER BY commodity, avg_modal DESC;
