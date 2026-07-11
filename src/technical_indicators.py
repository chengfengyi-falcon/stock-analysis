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
