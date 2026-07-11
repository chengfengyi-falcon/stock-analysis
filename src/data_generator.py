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
