-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 04d_latest_prices.sql — latest modal price per mandi-commodity
-- Source: analysis_daily_series (FAQ, dominant variety per mandi-commodity).
-- ALL dates (dense window + sparse live tail). The latest_date column is
-- the truth for each row — never label the whole pull "today": live-tail
-- rows are sparse (e.g. some series' latest row is 2026-11-30, not
-- 2026-12-02). Kisan Mode must show this date next to every price.
-- Output: data/analysis/latest_prices.csv
-- ============================================================================

SELECT market,
       commodity,
       dominant_variety,
       date AS latest_date,
       modal_price AS latest_modal,
       min_price AS latest_min,
       max_price AS latest_max,
       series_trading_days
FROM (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY market, commodity ORDER BY date DESC) AS rn
    FROM analysis_daily_series
)
WHERE rn = 1
ORDER BY commodity, market;
