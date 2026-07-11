# Stock Analysis System — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a complete, runnable stock analysis system with simulated data stored in MySQL, processed with Pandas, and visualized with Matplotlib + Plotly.

**Architecture:** data_generator → MySQL (via SQLAlchemy+PyMySQL) → Pandas analysis modules → visualization output. A main.py orchestrates the full pipeline. Each analysis module is independently callable.

**Tech Stack:** Python 3.10+, MySQL 9.x (Homebrew), SQLAlchemy 2.x, PyMySQL, Pandas, NumPy, Matplotlib, Seaborn, Plotly, Jupyter

## Global Constraints

- Python 3.10+ required
- MySQL server must be running locally (Homebrew: `mysql.server start`)
- Default DB credentials: root@localhost with no password (Homebrew default) or empty password
- Database name: `stock_analysis`
- All charts saved to `output/charts/`
- Geometric Brownian Motion for price simulation
- 20 stocks, 5 sectors, 5 years daily data

---

## File Structure Map

| File | Responsibility | Dependencies |
|------|---------------|--------------|
| `config.py` | DB connection config dict | none |
| `requirements.txt` | pip dependencies | none |
| `.gitignore` | Git ignore rules | none |
| `sql/01_create_tables.sql` | DDL for 3 tables | none |
| `sql/02_sample_queries.sql` | Example analytical SQL | 01_create_tables |
| `src/__init__.py` | Package marker | none |
| `src/db_manager.py` | SQLAlchemy engine, CRUD, query helpers | config |
| `src/data_generator.py` | Generate stock metadata + OHLCV prices | pandas, numpy |
| `src/technical_indicators.py` | MA, MACD, RSI, Bollinger Bands | pandas, numpy |
| `src/portfolio_analysis.py` | Returns, Sharpe, correlation, frontier | pandas, numpy |
| `src/strategy_backtest.py` | Dual MA crossover + metrics | pandas, numpy |
| `src/visualizations.py` | All Matplotlib + Plotly charts | pandas, matplotlib, seaborn, plotly |
| `main.py` | Pipeline orchestrator | all src modules, config |
| `notebooks/analysis_demo.ipynb` | Walkthrough notebook | all src modules |
| `README.md` | GitHub project README | none |

---

### Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `.gitignore`
- Create: `src/__init__.py`
- Create: `output/charts/.gitkeep`

**Interfaces:**
- Produces: `config.DB_CONFIG` dict with host/port/user/password/database keys
- Produces: `requirements.txt` with all pip dependencies

- [ ] **Step 1: Write requirements.txt**

```
sqlalchemy>=2.0
pymysql>=1.1
pandas>=2.0
numpy>=1.24
matplotlib>=3.7
seaborn>=0.12
plotly>=5.14
jupyter>=1.0
```

- [ ] **Step 2: Write config.py**

```python
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '',
    'database': 'stock_analysis',
    'charset': 'utf8mb4',
}
```

- [ ] **Step 3: Write .gitignore**

```
__pycache__/
*.py[cod]
.ipynb_checkpoints/
output/charts/*.png
output/charts/*.html
.DS_Store
*.egg-info/
.venv/
venv/
```

- [ ] **Step 4: Create directory structure and __init__.py**

```bash
mkdir -p src sql notebooks output/charts
touch src/__init__.py output/charts/.gitkeep
```

- [ ] **Step 5: Install dependencies**

```bash
pip3 install sqlalchemy pymysql pandas numpy matplotlib seaborn plotly jupyter
```

- [ ] **Step 6: Start MySQL server**

```bash
mysql.server start
```

- [ ] **Step 7: Commit**

```bash
git add requirements.txt config.py .gitignore src/__init__.py output/charts/.gitkeep
git commit -m "chore: project scaffolding with dependencies and config"
```

---

### Task 2: SQL DDL Scripts

**Files:**
- Create: `sql/01_create_tables.sql`
- Create: `sql/02_sample_queries.sql`

**Interfaces:**
- Produces: DDL that `db_manager.py` executes via `execute_sql_file()`

- [ ] **Step 1: Write sql/01_create_tables.sql**

```sql
CREATE DATABASE IF NOT EXISTS stock_analysis
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE stock_analysis;

DROP TABLE IF EXISTS indicators;
DROP TABLE IF EXISTS stock_prices;
DROP TABLE IF EXISTS stocks;

CREATE TABLE stocks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    symbol VARCHAR(10) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    sector VARCHAR(50) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE stock_prices (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    trade_date DATE NOT NULL,
    open DECIMAL(10,2) NOT NULL,
    high DECIMAL(10,2) NOT NULL,
    low DECIMAL(10,2) NOT NULL,
    close DECIMAL(10,2) NOT NULL,
    volume BIGINT NOT NULL,
    UNIQUE KEY uq_stock_date (stock_id, trade_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(id)
) ENGINE=InnoDB;

CREATE TABLE indicators (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    trade_date DATE NOT NULL,
    ma_5 DECIMAL(10,2),
    ma_10 DECIMAL(10,2),
    ma_20 DECIMAL(10,2),
    ma_60 DECIMAL(10,2),
    macd DECIMAL(10,4),
    signal DECIMAL(10,4),
    histogram DECIMAL(10,4),
    rsi DECIMAL(10,4),
    bb_upper DECIMAL(10,2),
    bb_middle DECIMAL(10,2),
    bb_lower DECIMAL(10,2),
    UNIQUE KEY uq_indicator_date (stock_id, trade_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(id)
) ENGINE=InnoDB;
```

- [ ] **Step 2: Write sql/02_sample_queries.sql**

```sql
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
```

- [ ] **Step 3: Commit**

```bash
git add sql/
git commit -m "feat: add SQL DDL and sample analytical queries"
```

---

### Task 3: Database Manager

**Files:**
- Create: `src/db_manager.py`

**Interfaces:**
- Consumes: `config.DB_CONFIG` dict
- Produces: `DatabaseManager` class

- [ ] **Step 1: Write src/db_manager.py**

```python
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
import config


class DatabaseManager:
    def __init__(self, db_config=None):
        cfg = db_config or config.DB_CONFIG
        self.database = cfg['database']
        base_url = f"mysql+pymysql://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}"
        self.base_engine = create_engine(f"{base_url}", echo=False)
        self.engine = create_engine(f"{base_url}/{self.database}", echo=False)

    def create_database(self):
        with self.base_engine.connect() as conn:
            conn.execute(text("COMMIT"))
            conn.execute(
                text(f"CREATE DATABASE IF NOT EXISTS {self.database} "
                     "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            )

    def execute_sql_file(self, filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            sql = f.read()
        statements = [s.strip() for s in sql.split(';') if s.strip()
                      and not s.strip().upper().startswith('USE ')
                      and not s.strip().upper().startswith('DROP DATABASE')
                      and not s.strip().upper().startswith('CREATE DATABASE')]
        with self.engine.connect() as conn:
            for stmt in statements:
                if stmt:
                    conn.execute(text(stmt))
            conn.commit()

    def create_tables(self):
        self.create_database()
        self.execute_sql_file('sql/01_create_tables.sql')

    def insert_stocks(self, df):
        df.to_sql('stocks', self.engine, if_exists='append', index=False)

    def insert_prices(self, df):
        df.to_sql('stock_prices', self.engine, if_exists='append', index=False,
                  chunksize=5000, method='multi')

    def insert_indicators(self, df):
        df.to_sql('indicators', self.engine, if_exists='append', index=False,
                  chunksize=5000, method='multi')

    def get_all_stocks(self):
        return pd.read_sql("SELECT * FROM stocks", self.engine)

    def get_stock_prices(self, stock_id=None):
        if stock_id:
            return pd.read_sql(
                f"SELECT * FROM stock_prices WHERE stock_id = {stock_id} "
                "ORDER BY trade_date", self.engine
            )
        return pd.read_sql(
            "SELECT sp.*, s.symbol, s.name, s.sector "
            "FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            "ORDER BY s.id, sp.trade_date", self.engine
        )

    def get_prices_with_symbols(self):
        return pd.read_sql(
            "SELECT sp.trade_date, s.symbol, sp.close "
            "FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            "ORDER BY sp.trade_date, s.symbol", self.engine
        )

    def get_sector_data(self, sector):
        return pd.read_sql(
            f"SELECT sp.*, s.symbol, s.name, s.sector "
            f"FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            f"WHERE s.sector = '{sector}' ORDER BY s.id, sp.trade_date",
            self.engine
        )

    def get_indicators(self, stock_id):
        return pd.read_sql(
            f"SELECT * FROM indicators WHERE stock_id = {stock_id} "
            "ORDER BY trade_date", self.engine
        )

    def clear_all_data(self):
        with self.engine.connect() as conn:
            conn.execute(text("DELETE FROM indicators"))
            conn.execute(text("DELETE FROM stock_prices"))
            conn.execute(text("DELETE FROM stocks"))
            conn.commit()
```

- [ ] **Step 2: Verify DB connection works**

```bash
python3 -c "
from src.db_manager import DatabaseManager
db = DatabaseManager()
db.create_database()
print('Database created OK')
db.create_tables()
print('Tables created OK')
"
```

Expected: `Database created OK` then `Tables created OK`

- [ ] **Step 3: Commit**

```bash
git add src/db_manager.py
git commit -m "feat: add DatabaseManager with SQLAlchemy + PyMySQL"
```

---

### Task 4: Data Generator

**Files:**
- Create: `src/data_generator.py`

**Interfaces:**
- Consumes: nothing (pure functions, no DB dependency)
- Produces: `generate_stock_metadata() -> pd.DataFrame`, `generate_price_data(stocks_df, start, end) -> pd.DataFrame`

- [ ] **Step 1: Write src/data_generator.py**

```python
import numpy as np
import pandas as pd


STOCK_DEFINITIONS = [
    # Tech
    ('AAPL', 'Apple Inc.', 'Technology'),
    ('MSFT', 'Microsoft Corp.', 'Technology'),
    ('GOOGL', 'Alphabet Inc.', 'Technology'),
    ('AMZN', 'Amazon.com Inc.', 'Technology'),
    # Finance
    ('JPM', 'JPMorgan Chase & Co.', 'Financial'),
    ('GS', 'Goldman Sachs Group', 'Financial'),
    ('BAC', 'Bank of America Corp.', 'Financial'),
    ('MS', 'Morgan Stanley', 'Financial'),
    # Energy
    ('XOM', 'Exxon Mobil Corp.', 'Energy'),
    ('CVX', 'Chevron Corp.', 'Energy'),
    ('COP', 'ConocoPhillips', 'Energy'),
    ('SLB', 'Schlumberger Ltd.', 'Energy'),
    # Healthcare
    ('JNJ', 'Johnson & Johnson', 'Healthcare'),
    ('PFE', 'Pfizer Inc.', 'Healthcare'),
    ('UNH', 'UnitedHealth Group', 'Healthcare'),
    ('ABBV', 'AbbVie Inc.', 'Healthcare'),
    # Consumer
    ('PG', 'Procter & Gamble Co.', 'Consumer'),
    ('KO', 'Coca-Cola Co.', 'Consumer'),
    ('WMT', 'Walmart Inc.', 'Consumer'),
    ('COST', 'Costco Wholesale Corp.', 'Consumer'),
]


def generate_stock_metadata():
    return pd.DataFrame(STOCK_DEFINITIONS, columns=['symbol', 'name', 'sector'])


def _generate_business_days(start_date, end_date):
    return pd.date_range(start=start_date, end=end_date, freq='B')


def _simulate_gbm_path(start_price, mu, sigma, n_days, dt=1/252, seed=None):
    if seed is not None:
        np.random.seed(seed)
    returns = np.random.normal((mu - 0.5 * sigma**2) * dt, sigma * np.sqrt(dt), n_days)
    price_path = start_price * np.exp(np.cumsum(returns))
    return price_path


def generate_price_data(stocks_df, start_date='2021-07-01', end_date='2026-06-30', seed=42):
    dates = _generate_business_days(start_date, end_date)
    n_days = len(dates)
    all_prices = []

    for idx, (_, stock) in enumerate(stocks_df.iterrows()):
        sector = stock['sector']
        symbol = stock['symbol']

        if sector == 'Technology':
            start_price = np.random.uniform(80, 300)
            mu = np.random.uniform(0.10, 0.20)
            sigma = np.random.uniform(0.25, 0.40)
        elif sector == 'Financial':
            start_price = np.random.uniform(40, 200)
            mu = np.random.uniform(0.05, 0.12)
            sigma = np.random.uniform(0.18, 0.30)
        elif sector == 'Energy':
            start_price = np.random.uniform(30, 150)
            mu = np.random.uniform(0.02, 0.10)
            sigma = np.random.uniform(0.22, 0.38)
        elif sector == 'Healthcare':
            start_price = np.random.uniform(50, 250)
            mu = np.random.uniform(0.06, 0.14)
            sigma = np.random.uniform(0.15, 0.25)
        else:
            start_price = np.random.uniform(40, 200)
            mu = np.random.uniform(0.04, 0.10)
            sigma = np.random.uniform(0.12, 0.20)

        close_prices = _simulate_gbm_path(start_price, mu, sigma, n_days, seed=seed + idx)

        np.random.seed(seed + idx + 1000)
        daily_returns = np.random.normal(0, sigma / np.sqrt(252), n_days)
        open_prices = close_prices / (1 + daily_returns * 0.3)

        high_prices = np.maximum(open_prices, close_prices) * (1 + np.abs(np.random.normal(0, 0.01, n_days)))
        low_prices = np.minimum(open_prices, close_prices) * (1 - np.abs(np.random.normal(0, 0.01, n_days)))

        volumes = np.random.lognormal(mean=15, sigma=0.8, size=n_days).astype(int)

        stock_data = pd.DataFrame({
            'stock_id': idx + 1,
            'trade_date': dates,
            'open': np.round(open_prices, 2),
            'high': np.round(high_prices, 2),
            'low': np.round(low_prices, 2),
            'close': np.round(close_prices, 2),
            'volume': volumes,
        })
        all_prices.append(stock_data)

    return pd.concat(all_prices, ignore_index=True)
```

- [ ] **Step 2: Verify data generation**

```bash
python3 -c "
from src.data_generator import generate_stock_metadata, generate_price_data
stocks = generate_stock_metadata()
print(f'Stocks: {len(stocks)}')
print(stocks.head())
prices = generate_price_data(stocks)
print(f'Price rows: {len(prices)}')
print(prices.head())
"
```

Expected: 20 stocks, ~25200 price rows

- [ ] **Step 3: Commit**

```bash
git add src/data_generator.py
git commit -m "feat: add stock data generator with GBM simulation"
```

---

### Task 5: Technical Indicators

**Files:**
- Create: `src/technical_indicators.py`

**Interfaces:**
- Consumes: price DataFrame (single stock, must have 'close' column)
- Produces: `compute_all_indicators(df) -> pd.DataFrame` with all indicator columns

- [ ] **Step 1: Write src/technical_indicators.py**

```python
import numpy as np
import pandas as pd


def compute_moving_averages(df):
    result = pd.DataFrame(index=df.index)
    result['trade_date'] = df['trade_date']
    result['stock_id'] = df['stock_id']
    result['ma_5'] = df['close'].rolling(window=5).mean().round(2)
    result['ma_10'] = df['close'].rolling(window=10).mean().round(2)
    result['ma_20'] = df['close'].rolling(window=20).mean().round(2)
    result['ma_60'] = df['close'].rolling(window=60).mean().round(2)
    return result


def compute_macd(df, fast=12, slow=26, signal=9):
    ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame({
        'macd': macd_line.round(4),
        'signal': signal_line.round(4),
        'histogram': histogram.round(4),
    }, index=df.index)


def compute_rsi(df, period=14):
    delta = df['close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return pd.DataFrame({'rsi': rsi.round(4)}, index=df.index)


def compute_bollinger_bands(df, period=20, num_std=2):
    middle = df['close'].rolling(window=period).mean()
    std = df['close'].rolling(window=period).std()
    upper = middle + num_std * std
    lower = middle - num_std * std
    return pd.DataFrame({
        'bb_upper': upper.round(2),
        'bb_middle': middle.round(2),
        'bb_lower': lower.round(2),
    }, index=df.index)


def compute_all_indicators(df):
    ma = compute_moving_averages(df)
    macd = compute_macd(df)
    rsi = compute_rsi(df)
    bb = compute_bollinger_bands(df)
    result = pd.concat([ma, macd, rsi, bb], axis=1)
    return result.dropna()
```

- [ ] **Step 2: Verify indicators compute correctly**

```bash
python3 -c "
import pandas as pd
import numpy as np
from src.technical_indicators import compute_all_indicators

dates = pd.date_range('2025-01-01', periods=200, freq='B')
df = pd.DataFrame({
    'trade_date': dates,
    'stock_id': [1]*200,
    'close': 100 + np.cumsum(np.random.randn(200) * 2),
})
result = compute_all_indicators(df)
print(f'Indicator rows: {len(result)}')
print(result.columns.tolist())
print(result.tail())
"
```

Expected: ~140 rows (200 - 60 NaN drops), 12 columns

- [ ] **Step 3: Commit**

```bash
git add src/technical_indicators.py
git commit -m "feat: add technical indicators (MA, MACD, RSI, Bollinger)"
```

---

### Task 6: Portfolio Analysis

**Files:**
- Create: `src/portfolio_analysis.py`

**Interfaces:**
- Consumes: prices DataFrame (pivoted: dates × symbols, values = close price)
- Produces: `compute_returns()`, `annualized_return()`, `annualized_volatility()`, `sharpe_ratio()`, `correlation_matrix()`, `efficient_frontier()`

- [ ] **Step 1: Write src/portfolio_analysis.py**

```python
import numpy as np
import pandas as pd


def compute_daily_returns(prices_pivot):
    return prices_pivot.pct_change().dropna()


def annualized_return(daily_returns):
    return daily_returns.mean() * 252


def annualized_volatility(daily_returns):
    return daily_returns.std() * np.sqrt(252)


def sharpe_ratio(daily_returns, risk_free_rate=0.03):
    excess = daily_returns.mean() * 252 - risk_free_rate
    vol = daily_returns.std() * np.sqrt(252)
    return (excess / vol.replace(0, np.nan)).round(4)


def correlation_matrix(daily_returns):
    return daily_returns.corr().round(4)


def max_drawdown(cumulative_returns):
    running_max = cumulative_returns.cummax()
    drawdown = (cumulative_returns - running_max) / running_max
    return drawdown.min()


def portfolio_stats(daily_returns, weights=None):
    if weights is None:
        n = len(daily_returns.columns)
        weights = np.ones(n) / n
    port_return = np.sum(daily_returns.mean() * weights) * 252
    port_vol = np.sqrt(np.dot(weights.T, np.dot(daily_returns.cov() * 252, weights)))
    port_sharpe = (port_return - 0.03) / port_vol if port_vol > 0 else 0
    return {
        'annual_return': round(port_return, 4),
        'annual_volatility': round(port_vol, 4),
        'sharpe_ratio': round(port_sharpe, 4),
    }


def efficient_frontier(daily_returns, num_portfolios=10000, risk_free_rate=0.03):
    n_assets = len(daily_returns.columns)
    mean_returns = daily_returns.mean() * 252
    cov_matrix = daily_returns.cov() * 252

    results = []
    np.random.seed(42)
    for _ in range(num_portfolios):
        w = np.random.random(n_assets)
        w /= w.sum()
        port_ret = np.sum(mean_returns * w)
        port_vol = np.sqrt(np.dot(w.T, np.dot(cov_matrix, w)))
        port_sharpe = (port_ret - risk_free_rate) / port_vol
        results.append({
            'return': port_ret,
            'volatility': port_vol,
            'sharpe': port_sharpe,
            'weights': w.tolist(),
        })

    ef_df = pd.DataFrame(results)
    ef_df = ef_df.sort_values('volatility').reset_index(drop=True)
    return ef_df


def get_best_portfolios(efficient_frontier_df):
    max_sharpe_idx = efficient_frontier_df['sharpe'].idxmax()
    min_vol_idx = efficient_frontier_df['volatility'].idxmin()
    return {
        'max_sharpe': efficient_frontier_df.iloc[max_sharpe_idx].to_dict(),
        'min_volatility': efficient_frontier_df.iloc[min_vol_idx].to_dict(),
    }
```

- [ ] **Step 2: Verify portfolio analysis**

```bash
python3 -c "
import pandas as pd
import numpy as np
from src.portfolio_analysis import *

np.random.seed(42)
dates = pd.date_range('2023-01-01', periods=500, freq='B')
data = {}
for sym in ['AAPL', 'MSFT', 'GOOGL', 'JPM', 'XOM']:
    data[sym] = 100 + np.cumsum(np.random.randn(500) * 2)
pivot = pd.DataFrame(data, index=dates)
returns = compute_daily_returns(pivot)
print(f'Ann return: {annualized_return(returns).round(4)}')
print(f'Ann vol: {annualized_volatility(returns).round(4)}')
print(f'Sharpe: {sharpe_ratio(returns)}')
print(f'Corr:\n{correlation_matrix(returns)}')
ef = efficient_frontier(returns, 1000)
print(f'EF portfolios: {len(ef)}')
best = get_best_portfolios(ef)
print(f'Max Sharpe: ret={best[\"max_sharpe\"][\"return\"]:.4f}, vol={best[\"max_sharpe\"][\"volatility\"]:.4f}')
"
```

Expected: All metrics computed, no errors

- [ ] **Step 3: Commit**

```bash
git add src/portfolio_analysis.py
git commit -m "feat: add portfolio analysis (returns, Sharpe, correlation, efficient frontier)"
```

---

### Task 7: Strategy Backtest

**Files:**
- Create: `src/strategy_backtest.py`

**Interfaces:**
- Consumes: single-stock price DataFrame with 'close' column
- Produces: `dual_ma_strategy(df, short, long) -> pd.DataFrame`, `compute_strategy_metrics(strategy_df) -> dict`

- [ ] **Step 1: Write src/strategy_backtest.py**

```python
import numpy as np
import pandas as pd


def dual_ma_strategy(prices_df, short_window=10, long_window=60):
    df = prices_df.copy()
    df = df.sort_values('trade_date').reset_index(drop=True)

    df['ma_short'] = df['close'].rolling(window=short_window).mean()
    df['ma_long'] = df['close'].rolling(window=long_window).mean()

    df['signal'] = 0
    df.loc[df['ma_short'] > df['ma_long'], 'signal'] = 1
    df.loc[df['ma_short'] <= df['ma_long'], 'signal'] = 0

    df['position'] = df['signal'].diff()

    df['daily_return'] = df['close'].pct_change()
    df['strategy_return'] = df['signal'].shift(1) * df['daily_return']

    df['cumulative_market'] = (1 + df['daily_return'].fillna(0)).cumprod()
    df['cumulative_strategy'] = (1 + df['strategy_return'].fillna(0)).cumprod()

    return df


def compute_strategy_metrics(strategy_df):
    df = strategy_df.dropna(subset=['strategy_return'])
    total_return = df['cumulative_strategy'].iloc[-1] - 1
    market_return = df['cumulative_market'].iloc[-1] - 1

    running_max = df['cumulative_strategy'].cummax()
    drawdown = (df['cumulative_strategy'] - running_max) / running_max
    max_dd = drawdown.min()

    trades = df[df['position'] == 1]
    wins = (df.loc[trades.index + 1, 'strategy_return'].values > 0).sum() if len(trades) > 0 else 0
    win_rate = wins / len(trades) if len(trades) > 0 else 0

    excess = df['strategy_return'].mean() * 252 - 0.03
    vol = df['strategy_return'].std() * np.sqrt(252)
    sharpe = excess / vol if vol > 0 else 0

    buy_hold_sharpe = ((df['daily_return'].mean() * 252 - 0.03) /
                       (df['daily_return'].std() * np.sqrt(252)))

    n_buys = (df['position'] == 1).sum()
    n_sells = (df['position'] == -1).sum()

    return {
        'total_return': round(total_return * 100, 2),
        'market_return': round(market_return * 100, 2),
        'excess_return': round((total_return - market_return) * 100, 2),
        'max_drawdown': round(max_dd * 100, 2),
        'sharpe_ratio': round(sharpe, 4),
        'market_sharpe': round(buy_hold_sharpe, 4),
        'win_rate': round(win_rate * 100, 2),
        'total_trades': len(trades),
        'buy_signals': n_buys,
        'sell_signals': n_sells,
    }
```

- [ ] **Step 2: Verify backtest**

```bash
python3 -c "
import pandas as pd
import numpy as np
from src.strategy_backtest import dual_ma_strategy, compute_strategy_metrics

np.random.seed(42)
dates = pd.date_range('2023-01-01', periods=500, freq='B')
close = 100 + np.cumsum(np.random.randn(500) * 1.5)
df = pd.DataFrame({'trade_date': dates, 'close': close})
result = dual_ma_strategy(df)
metrics = compute_strategy_metrics(result)
for k, v in metrics.items():
    print(f'{k}: {v}')
"
```

Expected: All metrics printed, no errors

- [ ] **Step 3: Commit**

```bash
git add src/strategy_backtest.py
git commit -m "feat: add dual MA crossover strategy backtest"
```

---

### Task 8: Visualizations

**Files:**
- Create: `src/visualizations.py`

**Interfaces:**
- Consumes: price/indicator/portfolio/strategy DataFrames
- Produces: PNG files in `output/charts/`, HTML files in `output/charts/`
- Key function: `generate_all_charts(db_manager, output_dir)` orchestrates everything

- [ ] **Step 1: Write src/visualizations.py**

```python
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots


plt.rcParams.update({
    'figure.dpi': 150,
    'savefig.dpi': 150,
    'savefig.bbox': 'tight',
    'font.size': 10,
})
sns.set_style('whitegrid')


def plot_price_with_ma(stock_symbol, prices_df, indicators_df, output_dir):
    fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True,
                              gridspec_kw={'height_ratios': [3, 1]})

    ax1 = axes[0]
    ax1.plot(prices_df['trade_date'], prices_df['close'], linewidth=0.8, color='black', label='Close')
    ax1.plot(indicators_df['trade_date'], indicators_df['ma_10'], linewidth=0.8, alpha=0.8, label='MA 10')
    ax1.plot(indicators_df['trade_date'], indicators_df['ma_60'], linewidth=0.8, alpha=0.8, label='MA 60')
    ax1.fill_between(indicators_df['trade_date'],
                     indicators_df['bb_upper'], indicators_df['bb_lower'],
                     alpha=0.15, color='blue', label='Bollinger Bands')
    ax1.set_title(f'{stock_symbol} — Price, MAs & Bollinger Bands', fontweight='bold')
    ax1.legend(loc='upper left', fontsize=8)
    ax1.set_ylabel('Price')

    ax2 = axes[1]
    ax2.bar(prices_df['trade_date'], prices_df['volume'], width=0.8, color='steelblue', alpha=0.6)
    ax2.set_ylabel('Volume')
    ax2.set_xlabel('Date')

    path = os.path.join(output_dir, f'{stock_symbol}_price_ma.png')
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_macd_rsi(stock_symbol, indicators_df, output_dir):
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

    ax1 = axes[0]
    ax1.plot(indicators_df['trade_date'], indicators_df['macd'], linewidth=0.8, label='MACD')
    ax1.plot(indicators_df['trade_date'], indicators_df['signal'], linewidth=0.8, label='Signal')
    colors = ['red' if v < 0 else 'green' for v in indicators_df['histogram']]
    ax1.bar(indicators_df['trade_date'], indicators_df['histogram'], width=0.8, color=colors, alpha=0.5)
    ax1.axhline(y=0, color='black', linewidth=0.5)
    ax1.set_title(f'{stock_symbol} — MACD', fontweight='bold')
    ax1.legend(loc='upper left', fontsize=8)

    ax2 = axes[1]
    ax2.plot(indicators_df['trade_date'], indicators_df['rsi'], linewidth=0.8, color='purple')
    ax2.axhline(y=70, color='red', linestyle='--', alpha=0.5)
    ax2.axhline(y=30, color='green', linestyle='--', alpha=0.5)
    ax2.fill_between(indicators_df['trade_date'], 70, 100, alpha=0.1, color='red')
    ax2.fill_between(indicators_df['trade_date'], 0, 30, alpha=0.1, color='green')
    ax2.set_ylim(0, 100)
    ax2.set_title(f'{stock_symbol} — RSI (14)', fontweight='bold')
    ax2.set_ylabel('RSI')
    ax2.set_xlabel('Date')

    path = os.path.join(output_dir, f'{stock_symbol}_macd_rsi.png')
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_correlation_heatmap(corr_df, output_dir):
    fig, ax = plt.subplots(figsize=(12, 10))
    mask = np.triu(np.ones_like(corr_df, dtype=bool), k=1)
    sns.heatmap(corr_df, mask=mask, annot=True, fmt='.2f', cmap='RdYlGn',
                center=0, vmin=-1, vmax=1, square=True, linewidths=0.5,
                cbar_kws={'shrink': 0.8}, ax=ax)
    ax.set_title('Stock Return Correlation Matrix', fontweight='bold', fontsize=14)

    path = os.path.join(output_dir, 'correlation_heatmap.png')
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_efficient_frontier(ef_df, symbols, output_dir):
    best = ef_df.loc[ef_df['sharpe'].idxmax()]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ef_df['volatility'], y=ef_df['return'],
        mode='markers',
        marker=dict(
            size=3,
            color=ef_df['sharpe'],
            colorscale='Viridis',
            colorbar=dict(title='Sharpe Ratio'),
            showscale=True,
        ),
        text=[f'Sharpe: {s:.3f}' for s in ef_df['sharpe']],
        hovertemplate='Vol: %{x:.3f}<br>Ret: %{y:.3f}<br>%{text}',
        name='Portfolios',
    ))
    fig.add_trace(go.Scatter(
        x=[best['volatility']], y=[best['return']],
        mode='markers',
        marker=dict(size=15, color='red', symbol='star'),
        name=f'Max Sharpe ({(best["return"]*100):.1f}%, {(best["volatility"]*100):.1f}%)',
    ))
    fig.update_layout(
        title='Efficient Frontier (Monte Carlo Simulation)',
        xaxis_title='Annualized Volatility',
        yaxis_title='Annualized Return',
        template='plotly_white',
        height=600,
    )
    path = os.path.join(output_dir, 'efficient_frontier.html')
    fig.write_html(path)
    return path


def plot_equity_curve(strategy_df, stock_symbol, metrics, output_dir):
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.plot(strategy_df['trade_date'], strategy_df['cumulative_strategy'],
            linewidth=1.2, color='blue', label='Strategy')
    ax.plot(strategy_df['trade_date'], strategy_df['cumulative_market'],
            linewidth=0.8, color='gray', alpha=0.7, label='Buy & Hold')
    ax.fill_between(strategy_df['trade_date'], 1, strategy_df['cumulative_strategy'],
                    alpha=0.1, color='blue')
    ax.set_title(f'{stock_symbol} — Dual MA Strategy Backtest', fontweight='bold')
    ax.set_ylabel('Cumulative Return')
    ax.legend(loc='upper left')

    text = (f"Total Ret: {metrics['total_return']}% | "
            f"Market Ret: {metrics['market_return']}% | "
            f"Sharpe: {metrics['sharpe_ratio']} | "
            f"Max DD: {metrics['max_drawdown']}% | "
            f"Win Rate: {metrics['win_rate']}%")
    ax.text(0.02, 0.02, text, transform=ax.transAxes, fontsize=8,
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
            verticalalignment='bottom')

    path = os.path.join(output_dir, f'{stock_symbol}_equity_curve.png')
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_sector_performance(sector_data, output_dir):
    fig, ax = plt.subplots(figsize=(12, 6))
    colors = sns.color_palette('Set2', n_colors=len(sector_data))
    x = np.arange(len(sector_data))
    bars = ax.bar(x, sector_data['avg_return'], color=colors, edgecolor='white')
    ax.set_xticks(x)
    ax.set_xticklabels(sector_data['sector'], fontsize=11)
    ax.set_title('Average Annual Return by Sector', fontweight='bold')
    ax.set_ylabel('Annualized Return')
    for bar, val in zip(bars, sector_data['avg_return']):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                f'{val:.2%}', ha='center', va='bottom', fontsize=10)
    path = os.path.join(output_dir, 'sector_performance.png')
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_interactive_ohlcv(prices_df, indicators_df, stock_symbol, output_dir):
    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.5, 0.25, 0.25],
        subplot_titles=(f'{stock_symbol} — OHLCV with Indicators', 'Volume', 'RSI')
    )

    fig.add_trace(go.Candlestick(
        x=prices_df['trade_date'],
        open=prices_df['open'], high=prices_df['high'],
        low=prices_df['low'], close=prices_df['close'],
        name='OHLC',
    ), row=1, col=1)

    last_60 = indicators_df.iloc[-60:]
    fig.add_trace(go.Scatter(
        x=last_60['trade_date'], y=last_60['bb_upper'],
        line=dict(color='gray', width=0.5), name='BB Upper',
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=last_60['trade_date'], y=last_60['bb_lower'],
        line=dict(color='gray', width=0.5), name='BB Lower',
        fill='tonexty', fillcolor='rgba(128,128,128,0.1)',
    ), row=1, col=1)

    fig.add_trace(go.Bar(
        x=prices_df['trade_date'], y=prices_df['volume'],
        name='Volume', marker_color='steelblue', opacity=0.5,
    ), row=2, col=1)

    fig.add_trace(go.Scatter(
        x=indicators_df['trade_date'], y=indicators_df['rsi'],
        line=dict(color='purple', width=1), name='RSI',
    ), row=3, col=1)
    fig.add_hline(y=70, line_dash='dash', line_color='red', opacity=0.5, row=3, col=1)
    fig.add_hline(y=30, line_dash='dash', line_color='green', opacity=0.5, row=3, col=1)

    fig.update_layout(
        template='plotly_white', height=800,
        xaxis_rangeslider_visible=False,
        showlegend=False,
    )
    fig.update_yaxes(title_text='Price', row=1, col=1)
    fig.update_yaxes(title_text='Volume', row=2, col=1)
    fig.update_yaxes(title_text='RSI', row=3, col=1, range=[0, 100])

    path = os.path.join(output_dir, f'{stock_symbol}_interactive.html')
    fig.write_html(path)
    return path


def generate_all_charts(db, output_dir='output/charts'):
    os.makedirs(output_dir, exist_ok=True)
    charts = []

    stocks = db.get_all_stocks()
    sample_symbol = stocks.iloc[0]['symbol']

    sample_prices = db.get_stock_prices(1)
    sample_indicators = db.get_indicators(1)
    sample_indicators = sample_indicators.merge(
        sample_prices[['trade_date']], on='trade_date', how='inner'
    )

    charts.append(plot_price_with_ma(sample_symbol, sample_prices, sample_indicators, output_dir))
    charts.append(plot_macd_rsi(sample_symbol, sample_indicators, output_dir))
    charts.append(plot_interactive_ohlcv(sample_prices, sample_indicators, sample_symbol, output_dir))

    prices_pivot = db.get_prices_with_symbols()
    prices_pivot = prices_pivot.pivot(index='trade_date', columns='symbol', values='close')
    from src.portfolio_analysis import compute_daily_returns, correlation_matrix, efficient_frontier
    returns = compute_daily_returns(prices_pivot)
    corr_df = correlation_matrix(returns)
    charts.append(plot_correlation_heatmap(corr_df, output_dir))

    ef_df = efficient_frontier(returns)
    charts.append(plot_efficient_frontier(ef_df, stocks['symbol'].tolist(), output_dir))

    from src.strategy_backtest import dual_ma_strategy, compute_strategy_metrics
    strategy_df = dual_ma_strategy(sample_prices)
    metrics = compute_strategy_metrics(strategy_df)
    charts.append(plot_equity_curve(strategy_df, sample_symbol, metrics, output_dir))

    sector_returns = {}
    for sector in stocks['sector'].unique():
        sector_symbols = stocks[stocks['sector'] == sector]['symbol'].tolist()
        sector_rets = returns[sector_symbols].mean(axis=1)
        sector_returns[sector] = (1 + sector_rets).prod() ** (252 / len(sector_rets)) - 1
    sector_df = pd.DataFrame([
        {'sector': k, 'avg_return': v} for k, v in sector_returns.items()
    ]).sort_values('avg_return', ascending=False)
    charts.append(plot_sector_performance(sector_df, output_dir))

    print(f'Generated {len(charts)} charts:')
    for c in charts:
        print(f'  {c}')
    return charts
```

- [ ] **Step 2: Commit**

```bash
git add src/visualizations.py
git commit -m "feat: add visualization module (Matplotlib + Plotly charts)"
```

---

### Task 9: Main Entry Point

**Files:**
- Create: `main.py`

**Interfaces:**
- Consumes: all src modules, config
- Produces: end-to-end pipeline execution with console output

- [ ] **Step 1: Write main.py**

```python
#!/usr/bin/env python3
"""Stock Analysis Pipeline — one-click run."""

import sys
import time
from src.db_manager import DatabaseManager
from src.data_generator import generate_stock_metadata, generate_price_data
from src.technical_indicators import compute_all_indicators
from src.portfolio_analysis import (
    compute_daily_returns, annualized_return, annualized_volatility,
    sharpe_ratio, correlation_matrix, efficient_frontier,
    get_best_portfolios, portfolio_stats,
)
from src.strategy_backtest import dual_ma_strategy, compute_strategy_metrics
from src.visualizations import generate_all_charts


def main():
    print('=' * 60)
    print('  Stock Analysis Pipeline')
    print('=' * 60)

    t0 = time.time()

    # 1. Connect & init DB
    print('\n[1/7] Connecting to MySQL...')
    db = DatabaseManager()
    db.create_tables()
    print('  Tables ready.')

    # 2. Generate data
    print('\n[2/7] Generating stock data (20 stocks, 5 years)...')
    stocks_df = generate_stock_metadata()
    prices_df = generate_price_data(stocks_df)
    print(f'  Generated {len(stocks_df)} stocks, {len(prices_df):,} price rows.')

    # 3. Insert into MySQL
    print('\n[3/7] Inserting data into MySQL...')
    db.insert_stocks(stocks_df)
    db.insert_prices(prices_df)
    print('  Data inserted.')

    # 4. Compute technical indicators
    print('\n[4/7] Computing technical indicators...')
    indicators_list = []
    for stock_id in range(1, len(stocks_df) + 1):
        stock_prices = db.get_stock_prices(stock_id)
        ind = compute_all_indicators(stock_prices)
        indicators_list.append(ind)
    all_indicators = indicators_list[0]
    for ind in indicators_list[1:]:
        all_indicators = all_indicators.concat([all_indicators, ind]) if not all_indicators.empty else ind
    db.insert_indicators(all_indicators)
    print(f'  Computed indicators for {len(stocks_df)} stocks.')

    # 5. Portfolio analysis
    print('\n[5/7] Running portfolio analysis...')
    prices_pivot = db.get_prices_with_symbols()
    prices_pivot = prices_pivot.pivot(index='trade_date', columns='symbol', values='close')
    daily_returns = compute_daily_returns(prices_pivot)

    ann_returns = annualized_return(daily_returns)
    ann_vol = annualized_volatility(daily_returns)
    sharpe = sharpe_ratio(daily_returns)
    corr = correlation_matrix(daily_returns)

    print(f'  Top 5 by Sharpe ratio:')
    for sym in sharpe.nlargest(5).index:
        print(f'    {sym}: Sharpe={sharpe[sym]:.3f}, Return={ann_returns[sym]:.2%}, Vol={ann_vol[sym]:.2%}')

    ef_df = efficient_frontier(daily_returns)
    best = get_best_portfolios(ef_df)
    print(f'  Max Sharpe portfolio: ret={best["max_sharpe"]["return"]:.2%}, '
          f'vol={best["max_sharpe"]["volatility"]:.2%}')

    equal_weight_stats = portfolio_stats(daily_returns)
    print(f'  Equal-weight portfolio: ret={equal_weight_stats["annual_return"]:.2%}, '
          f'sharpe={equal_weight_stats["sharpe_ratio"]:.3f}')

    # 6. Strategy backtest
    print('\n[6/7] Running strategy backtest (sample stock)...')
    sample_prices = db.get_stock_prices(1)
    sample_symbol = stocks_df.iloc[0]['symbol']
    strategy_df = dual_ma_strategy(sample_prices)
    strategy_metrics = compute_strategy_metrics(strategy_df)
    print(f'  {sample_symbol} Dual MA Strategy:')
    for k, v in strategy_metrics.items():
        print(f'    {k}: {v}')

    # 7. Generate charts
    print('\n[7/7] Generating visualizations...')
    charts = generate_all_charts(db, 'output/charts')

    elapsed = time.time() - t0
    print(f'\n{"=" * 60}')
    print(f'  Pipeline complete in {elapsed:.1f}s')
    print(f'  Charts saved to output/charts/')
    print(f'{"=" * 60}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
```

- [ ] **Step 2: Run the full pipeline**

```bash
cd /Users/wuqqi/stock-analysis && python3 main.py
```

Expected: All 7 steps complete, charts generated

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "feat: add main pipeline orchestrator"
```

---

### Task 10: Jupyter Notebook

**Files:**
- Create: `notebooks/analysis_demo.ipynb`

- [ ] **Step 1: Write the notebook**

Create a Jupyter notebook with these cells:

Cell 1 (markdown):
```markdown
# Stock Analysis Demo
## MySQL + Pandas Financial Data Analysis Pipeline
```

Cell 2 (code):
```python
import sys
sys.path.insert(0, '..')
import pandas as pd
import numpy as np
from src.db_manager import DatabaseManager
from src.data_generator import generate_stock_metadata, generate_price_data
from src.technical_indicators import compute_all_indicators
from src.portfolio_analysis import *
from src.strategy_backtest import dual_ma_strategy, compute_strategy_metrics
import matplotlib.pyplot as plt
import seaborn as sns
```

Cell 3 (code):
```python
db = DatabaseManager()
stocks = db.get_all_stocks()
print(f"Loaded {len(stocks)} stocks")
stocks
```

Cell 4 (code):
```python
prices = db.get_stock_prices(1)
prices.head()
```

Cell 5 (code):
```python
prices_pivot = db.get_prices_with_symbols()
prices_pivot = prices_pivot.pivot(index='trade_date', columns='symbol', values='close')
returns = compute_daily_returns(prices_pivot)
returns.head()
```

Cell 6 (code):
```python
sharpe = sharpe_ratio(returns)
sharpe.sort_values(ascending=False).plot(kind='barh', figsize=(10, 8))
plt.title('Sharpe Ratio by Stock')
plt.show()
```

Cell 7 (code):
```python
corr = correlation_matrix(returns)
plt.figure(figsize=(14, 12))
sns.heatmap(corr, annot=True, fmt='.2f', cmap='RdYlGn', center=0)
plt.title('Return Correlation Matrix')
plt.show()
```

Cell 8 (code):
```python
sample = db.get_stock_prices(1)
strat = dual_ma_strategy(sample)
metrics = compute_strategy_metrics(strat)
plt.figure(figsize=(14, 6))
plt.plot(strat['trade_date'], strat['cumulative_strategy'], label='Strategy')
plt.plot(strat['trade_date'], strat['cumulative_market'], label='Buy & Hold', alpha=0.6)
plt.legend()
plt.title(f"Dual MA Crossover — {stocks.iloc[0]['symbol']}")
plt.show()
for k, v in metrics.items():
    print(f"  {k}: {v}")
```

- [ ] **Step 2: Commit**

```bash
git add notebooks/
git commit -m "feat: add Jupyter notebook demo"
```

---

### Task 11: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README.md**

```markdown
# Stock Analysis System

A financial data analysis project using **MySQL + Python Pandas** for simulating, storing, processing, and visualizing stock market data.

## Features

- **Data Simulation**: 20 stocks across 5 sectors, 5 years of daily OHLCV data using Geometric Brownian Motion
- **MySQL Storage**: SQLAlchemy + PyMySQL for efficient data persistence and querying
- **Technical Indicators**: MA, MACD, RSI, Bollinger Bands
- **Portfolio Analysis**: Returns, volatility, Sharpe ratio, correlation matrix, efficient frontier
- **Strategy Backtest**: Dual moving average crossover with performance metrics
- **Visualizations**: Static charts (Matplotlib/Seaborn) + Interactive charts (Plotly)

## Architecture

```
data_generator → MySQL (stocks/stock_prices/indicators)
                      ↓
              Pandas Analysis (SQL queries → DataFrame)
                      ↓
              Visualization (Matplotlib + Plotly)
```

## Quick Start

### Prerequisites

- Python 3.10+
- MySQL 8.0+ (Homebrew: `brew install mysql`)
- MySQL server running: `mysql.server start`

### Setup

```bash
git clone <repo-url>
cd stock-analysis
pip install -r requirements.txt
```

### Run

```bash
mysql.server start        # Ensure MySQL is running
python main.py            # Full pipeline: generate → store → analyze → visualize
```

Open `notebooks/analysis_demo.ipynb` for interactive exploration.

## Project Structure

```
stock-analysis/
├── main.py                 # One-click pipeline entry
├── config.py               # MySQL connection settings
├── requirements.txt        # Python dependencies
├── sql/
│   ├── 01_create_tables.sql
│   └── 02_sample_queries.sql
├── src/
│   ├── data_generator.py       # Stock data simulation (GBM)
│   ├── db_manager.py           # SQLAlchemy CRUD operations
│   ├── technical_indicators.py # MA, MACD, RSI, Bollinger
│   ├── portfolio_analysis.py   # Returns, Sharpe, correlation, frontier
│   ├── strategy_backtest.py    # Dual MA crossover backtest
│   └── visualizations.py       # Matplotlib + Plotly charts
├── notebooks/
│   └── analysis_demo.ipynb
└── output/
    └── charts/                 # Generated PNG + HTML charts
```

## Charts Generated

| Chart | File |
|-------|------|
| Price with MAs & Bollinger Bands | `<SYMBOL>_price_ma.png` |
| MACD + RSI | `<SYMBOL>_macd_rsi.png` |
| Correlation Heatmap | `correlation_heatmap.png` |
| Efficient Frontier (interactive) | `efficient_frontier.html` |
| Equity Curve | `<SYMBOL>_equity_curve.png` |
| Sector Performance | `sector_performance.png` |
| Interactive OHLCV (Plotly) | `<SYMBOL>_interactive.html` |

## Tech Stack

- **Python 3.10+** with pandas, numpy, scipy
- **MySQL** for data persistence
- **SQLAlchemy + PyMySQL** for database connectivity
- **Matplotlib + Seaborn** for static visualization
- **Plotly** for interactive visualization
- **Jupyter** for notebook exploration

## License

MIT
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with setup and usage instructions"
```

---

### Task 12: Full Integration Run & Verification

**Files:**
- None (verification only)

- [ ] **Step 1: Verify MySQL is running**

```bash
mysql.server start 2>/dev/null; mysqladmin ping 2>/dev/null && echo "MySQL OK" || echo "MySQL NOT RUNNING"
```

- [ ] **Step 2: Run the full pipeline**

```bash
cd /Users/wuqqi/stock-analysis && python3 main.py
```

Expected output: All 7 steps complete without errors, charts in `output/charts/`.

- [ ] **Step 3: Verify output files exist**

```bash
ls -la /Users/wuqqi/stock-analysis/output/charts/
```

Expected: 7 chart files (mix of .png and .html).

- [ ] **Step 4: Verify database has data**

```bash
mysql -u root -e "USE stock_analysis; SELECT COUNT(*) AS stocks FROM stocks; SELECT COUNT(*) AS prices FROM stock_prices; SELECT COUNT(*) AS indicators FROM indicators;"
```

Expected: 20 stocks, ~25200 prices, ~23200 indicators.

- [ ] **Step 5: Final commit**

```bash
cd /Users/wuqqi/stock-analysis && git add -A && git status
```
