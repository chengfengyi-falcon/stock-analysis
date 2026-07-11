-- Top 5 stocks by average daily volume (last 30 days)
SELECT s.symbol, s.name,
       ROUND(AVG(sp.volume)) AS avg_volume,
       ROUND(AVG(sp.close), 2) AS avg_close
FROM stock_prices sp
JOIN stocks s ON sp.stock_id = s.id
WHERE sp.trade_date >= DATE_SUB((SELECT MAX(trade_date) FROM stock_prices), INTERVAL 30 DAY)
GROUP BY s.id, s.symbol, s.name
ORDER BY avg_volume DESC
LIMIT 5;

-- Best performing stock by total return
SELECT s.symbol, s.name,
       ROUND(first_price.close, 2) AS first_close,
       ROUND(last_price.close, 2) AS last_close,
       ROUND((last_price.close - first_price.close) / first_price.close * 100, 2) AS total_return_pct
FROM stocks s
JOIN stock_prices first_price ON s.id = first_price.stock_id
JOIN stock_prices last_price ON s.id = last_price.stock_id
JOIN (
    SELECT stock_id, MIN(trade_date) AS first_date, MAX(trade_date) AS last_date
    FROM stock_prices GROUP BY stock_id
) dates ON s.id = dates.stock_id
WHERE first_price.trade_date = dates.first_date
  AND last_price.trade_date = dates.last_date
ORDER BY total_return_pct DESC;

-- Sector performance summary
SELECT s.sector,
       COUNT(DISTINCT s.id) AS stock_count,
       ROUND(AVG(sp.close), 2) AS avg_price,
       ROUND(STDDEV(sp.close), 2) AS price_stddev
FROM stock_prices sp
JOIN stocks s ON sp.stock_id = s.id
GROUP BY s.sector
ORDER BY avg_price DESC;

-- Stocks with RSI oversold (< 30) on the most recent date
SELECT s.symbol, s.name, i.rsi, sp.close
FROM indicators i
JOIN stocks s ON i.stock_id = s.id
JOIN stock_prices sp ON i.stock_id = sp.stock_id AND i.trade_date = sp.trade_date
WHERE i.trade_date = (SELECT MAX(trade_date) FROM indicators)
  AND i.rsi < 30
ORDER BY i.rsi ASC;

-- MACD golden cross (MACD crosses above signal) in the last 10 trading days
SELECT s.symbol, s.name, i.trade_date, i.macd, i.signal
FROM indicators i
JOIN stocks s ON i.stock_id = s.id
WHERE i.trade_date >= DATE_SUB((SELECT MAX(trade_date) FROM indicators), INTERVAL 10 DAY)
  AND i.histogram > 0
  AND i.macd > i.signal
ORDER BY i.trade_date DESC, s.symbol;
