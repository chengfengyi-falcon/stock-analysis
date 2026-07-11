# Stock Analysis System — Design Spec

## Overview

A financial trading data analysis project that simulates 20 stocks over 5 years of daily OHLCV data, stores it in MySQL, processes it with Python Pandas, and visualizes results with Matplotlib + Plotly.

## Architecture

```
data_generator.py → MySQL (stocks / stock_prices / indicators)
                         ↓
db_manager.py (SQLAlchemy + PyMySQL)
                         ↓
pandas DataFrame (analysis)
                         ↓
visualizations.py (Matplotlib + Plotly)
```

## Database Schema

### stocks
| Column | Type | Description |
|--------|------|-------------|
| id | INT PK AUTO_INCREMENT | Stock ID |
| symbol | VARCHAR(10) | Ticker symbol |
| name | VARCHAR(100) | Company name |
| sector | VARCHAR(50) | Industry sector |

### stock_prices
| Column | Type | Description |
|--------|------|-------------|
| id | BIGINT PK AUTO_INCREMENT | Row ID |
| stock_id | INT FK → stocks.id | Reference to stock |
| trade_date | DATE | Trading date |
| open | DECIMAL(10,2) | Open price |
| high | DECIMAL(10,2) | High price |
| low | DECIMAL(10,2) | Low price |
| close | DECIMAL(10,2) | Close price |
| volume | BIGINT | Volume |
| UNIQUE(stock_id, trade_date) | | |

### indicators
| Column | Type | Description |
|--------|------|-------------|
| id | BIGINT PK AUTO_INCREMENT | Row ID |
| stock_id | INT FK | Reference |
| trade_date | DATE | Trading date |
| ma_5 / ma_10 / ma_20 / ma_60 | DECIMAL(10,2) | Moving averages |
| macd / signal / histogram | DECIMAL(10,4) | MACD components |
| rsi | DECIMAL(10,4) | RSI (14-day) |
| bb_upper / bb_middle / bb_lower | DECIMAL(10,2) | Bollinger Bands |

## Modules

### 1. Data Generator (`src/data_generator.py`)
- Generate 20 stocks across 5 sectors (Tech, Finance, Energy, Healthcare, Consumer)
- 5 years of daily data (~252 trading days/year × 5 = ~1260 rows per stock, ~25200 total)
- Geometric Brownian Motion with drift and volatility per stock
- Realistic price behavior: different starting prices, trends, and volatility

### 2. Database Manager (`src/db_manager.py`)
- SQLAlchemy engine + session management
- Create tables from DDL scripts
- Bulk insert with `to_sql` from pandas
- Query helpers: get stock prices, get sector data, get date ranges

### 3. Technical Indicators (`src/technical_indicators.py`)
- Compute: MA(5/10/20/60), MACD(12,26,9), RSI(14), Bollinger Bands(20,2)
- Save results to MySQL `indicators` table
- Return DataFrames for visualization

### 4. Portfolio Analysis (`src/portfolio_analysis.py`)
- Daily returns, annualized return & volatility
- Sharpe ratio (assuming 3% risk-free rate)
- Correlation matrix heatmap
- Efficient frontier (Monte Carlo simulation)

### 5. Strategy Backtest (`src/strategy_backtest.py`)
- Dual moving average crossover strategy (MA10/MA60)
- Metrics: cumulative return, max drawdown, win rate, Sharpe ratio
- Equity curve plot

### 6. Visualizations (`src/visualizations.py`)
- Static charts (Matplotlib/Seaborn): candlestick-style OHLC, correlation heatmap, equity curve
- Interactive charts (Plotly): OHLC with indicators overlay, efficient frontier
- Save all charts to `output/charts/`

## File Structure

```
stock-analysis/
├── README.md
├── requirements.txt
├── config.py
├── main.py
├── sql/
│   ├── 01_create_tables.sql
│   └── 02_sample_queries.sql
├── src/
│   ├── __init__.py
│   ├── data_generator.py
│   ├── db_manager.py
│   ├── technical_indicators.py
│   ├── portfolio_analysis.py
│   ├── strategy_backtest.py
│   └── visualizations.py
├── notebooks/
│   └── analysis_demo.ipynb
└── output/
    └── charts/
```

## Dependencies

- Python 3.10+
- SQLAlchemy + PyMySQL (MySQL connection)
- pandas, numpy (data processing)
- matplotlib, seaborn (static visualization)
- plotly (interactive visualization)
- jupyter (notebook)

## Non-Goals
- Real-time data feeds
- Web UI or API
- Production deployment
