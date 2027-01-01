-- 09_forecast_baseline.sql — honest forecast baseline, backtested.
-- Forecast for a day = mean modal of previous 30 trading sessions.
-- Scored one-step-ahead on each series' last 90 dense-window days.
-- This is a baseline to beat, NOT a price prediction service: mandi
-- prices jump on arrivals/weather/policy that this model cannot see.
WITH ranked AS (
    SELECT market, commodity, date, modal_price,
           ROW_NUMBER() OVER (PARTITION BY market, commodity ORDER BY date) AS rn,
           COUNT(*) OVER (PARTITION BY market, commodity) AS total_days,
           AVG(modal_price) OVER (PARTITION BY market, commodity ORDER BY date
               ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING) AS forecast_30d_ma,
           COUNT(*) OVER (PARTITION BY market, commodity ORDER BY date
               ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING) AS n_prev
    FROM analysis_daily_series
    WHERE is_dense_window = 1
)
SELECT market, commodity,
       COUNT(*) AS scored_days,
       ROUND(AVG(ABS(modal_price - forecast_30d_ma)), 0) AS mae_rs,
       ROUND(AVG(ABS(modal_price - forecast_30d_ma) / modal_price) * 100, 1) AS mape_pct,
       ROUND(AVG(modal_price), 0) AS mean_modal
FROM ranked
WHERE n_prev = 30 AND rn > total_days - 90
GROUP BY market, commodity
HAVING COUNT(*) >= 60
ORDER BY mape_pct;
