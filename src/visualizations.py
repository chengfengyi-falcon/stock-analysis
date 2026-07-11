import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import plotly.graph_objects as go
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
    ax1.set_title(f'{stock_symbol} - Price, MAs & Bollinger Bands', fontweight='bold')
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
    ax1.set_title(f'{stock_symbol} - MACD', fontweight='bold')
    ax1.legend(loc='upper left', fontsize=8)

    ax2 = axes[1]
    ax2.plot(indicators_df['trade_date'], indicators_df['rsi'], linewidth=0.8, color='purple')
    ax2.axhline(y=70, color='red', linestyle='--', alpha=0.5)
    ax2.axhline(y=30, color='green', linestyle='--', alpha=0.5)
    ax2.fill_between(indicators_df['trade_date'], 70, 100, alpha=0.1, color='red')
    ax2.fill_between(indicators_df['trade_date'], 0, 30, alpha=0.1, color='green')
    ax2.set_ylim(0, 100)
    ax2.set_title(f'{stock_symbol} - RSI (14)', fontweight='bold')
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
    ax.set_title(f'{stock_symbol} - Dual MA Strategy Backtest', fontweight='bold')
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
        subplot_titles=(f'{stock_symbol} - OHLCV with Indicators', 'Volume', 'RSI')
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
