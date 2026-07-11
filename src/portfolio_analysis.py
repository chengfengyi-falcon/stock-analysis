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
