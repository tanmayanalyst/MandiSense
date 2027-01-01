-- 08_mandi_correlation.sql — do mandis move together?
-- Pearson correlation of daily modal prices for the same crop across
-- mandi pairs, dense window only, pairs with >=100 common trading days.
-- High r = prices move together (arbitrage/spread is about level, not
-- direction); low r = local supply/demand dominates.
WITH pairs AS (
    SELECT a.commodity, a.market AS market_a, b.market AS market_b,
           COUNT(*) AS n_days,
           SUM(a.modal_price) AS sx, SUM(b.modal_price) AS sy,
           SUM(a.modal_price * b.modal_price) AS sxy,
           SUM(a.modal_price * a.modal_price) AS sxx,
           SUM(b.modal_price * b.modal_price) AS syy
    FROM analysis_daily_series a
    JOIN analysis_daily_series b
      ON b.commodity = a.commodity AND b.date = a.date AND b.market > a.market
    WHERE a.is_dense_window = 1 AND b.is_dense_window = 1
    GROUP BY a.commodity, a.market, b.market
    HAVING COUNT(*) >= 100
)
SELECT commodity, market_a, market_b, n_days,
       ROUND((n_days*sxy - sx*sy) /
             (SQRT(n_days*sxx - sx*sx) * SQRT(n_days*syy - sy*sy)), 3) AS pearson_r
FROM pairs
ORDER BY commodity, pearson_r DESC;
