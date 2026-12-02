-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 03c_best_window_by_mandi_monthly.sql — best-selling months per mandi-crop
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity)
-- Window: DENSE window only (2025-01-01 -> 2026-04-20).
-- Same monthly logic as 03b, split by mandi — used by the dashboard's
-- per-mandi view and by Kisan Mode ("is mandi me is fasal ka best mahina").
-- Series with <50 trading days (Ujjain Maize, Khandwa Garlic, Mandsaur
-- Gram) appear here but must not drive headline claims.
-- Output: data/analysis/best_window_by_mandi_monthly.csv
-- ============================================================================

SELECT market,
       commodity,
       CAST(strftime('%m', date) AS INTEGER) AS month_no,
       COUNT(*) AS n_obs,
       ROUND(AVG(modal_price), 0) AS avg_modal,
       ROUND(MIN(modal_price), 0) AS min_modal,
       ROUND(MAX(modal_price), 0) AS max_modal
FROM analysis_daily_series
WHERE is_dense_window = 1
GROUP BY market, commodity, month_no
ORDER BY market, commodity, avg_modal DESC;
