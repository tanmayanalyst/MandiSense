-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 03b_best_window_monthly.sql — best-selling months per crop
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity)
-- Window: DENSE window only (2025-01-01 -> 2026-04-20), pooled across all
-- 7 mandis. n_years shows the imbalance: Jan-Apr have 2025 + 2026 data,
-- May-Dec have 2025 only. Rank by avg_modal DESC within each crop.
-- Output: data/analysis/best_window_monthly.csv
-- ============================================================================

SELECT commodity,
       CAST(strftime('%m', date) AS INTEGER) AS month_no,
       COUNT(*) AS n_obs,
       COUNT(DISTINCT market) AS n_mandis,
       COUNT(DISTINCT strftime('%Y', date)) AS n_years,
       ROUND(AVG(modal_price), 0) AS avg_modal,
       ROUND(MIN(modal_price), 0) AS min_modal,
       ROUND(MAX(modal_price), 0) AS max_modal
FROM analysis_daily_series
WHERE is_dense_window = 1
GROUP BY commodity, month_no
ORDER BY commodity, avg_modal DESC;
