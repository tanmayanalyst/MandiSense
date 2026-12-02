-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 01_price_trends.sql — daily modal price + 7/30-trading-day moving averages
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity)
-- Window: DENSE window only (2025-01-01 -> 2026-04-20). The sparse live
-- tail (Sep-Dec 2026) is excluded: a moving average across a 5-month gap
-- would be meaningless. Latest prices live in 04d_latest_prices.sql.
-- "Trading-day" MA: averages over trading sessions, not calendar days
-- (mandis do not trade every calendar day). MA is NULL until the window
-- is full (7 / 30 sessions). NULL min_price rows (2 Ujjain Soybean rows)
-- do not affect modal-based MAs.
-- Output: data/analysis/price_trends_ma.csv
-- ============================================================================

SELECT market,
       commodity,
       dominant_variety,
       date,
       modal_price,
       min_price,
       max_price,
       CASE WHEN ROW_NUMBER() OVER w >= 7
            THEN ROUND(AVG(modal_price) OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2)
       END AS ma_7d,
       CASE WHEN ROW_NUMBER() OVER w >= 30
            THEN ROUND(AVG(modal_price) OVER (w ROWS BETWEEN 29 PRECEDING AND CURRENT ROW), 2)
       END AS ma_30d,
       'dense 2025-01-01 to 2026-04-20' AS data_window
FROM analysis_daily_series
WHERE is_dense_window = 1
WINDOW w AS (PARTITION BY market, commodity ORDER BY date)
ORDER BY market, commodity, date;
