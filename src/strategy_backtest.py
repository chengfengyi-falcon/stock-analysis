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
