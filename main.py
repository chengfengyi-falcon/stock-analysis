#!/usr/bin/env python3
"""Stock Analysis Pipeline - one-click run."""

import sys
import time
import traceback
import pandas as pd
from datetime import date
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
from src.logger import RunLogger


def main():
    logger = RunLogger()

    print('=' * 60)
    print('  Stock Analysis Pipeline')
    print('=' * 60)

    t0 = time.time()

    # 1. Connect & init DB
    print('\n[1/7] Connecting to MySQL...')
    logger.start_step('Connect to MySQL')
    try:
        db = DatabaseManager()
        db.create_tables()
        logger.end_step('Connect to MySQL', 'success', 'Tables ready')
        print('  Tables ready.')
    except Exception as e:
        logger.end_step('Connect to MySQL', 'failure', str(e))
        logger.finish(False, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    # 2. Generate data (5-year window ending today, seed rotates every 2 days)
    print('\n[2/7] Generating stock data (20 stocks, 5 years)...')
    logger.start_step('Generate stock data')
    try:
        end_date = date.today()
        start_date = end_date.replace(year=end_date.year - 5)
        run_seed = end_date.toordinal() // 2
        stocks_df = generate_stock_metadata()
        prices_df = generate_price_data(stocks_df,
                                         start_date=start_date.isoformat(),
                                         end_date=end_date.isoformat(),
                                         seed=run_seed)
        logger.end_step('Generate stock data', 'success',
                        f'{len(stocks_df)} stocks, {len(prices_df):,} price rows')
        print(f'  Generated {len(stocks_df)} stocks, {len(prices_df):,} price rows.')
    except Exception as e:
        logger.end_step('Generate stock data', 'failure', str(e))
        logger.finish(False, summary={'stocks': 0, 'price_rows': 0}, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    # 3. Clear old data & insert into MySQL
    print('\n[3/7] Inserting data into MySQL...')
    logger.start_step('Insert into MySQL')
    try:
        db.clear_all_data()
        db.insert_stocks(stocks_df)
        db.insert_prices(prices_df)
        logger.end_step('Insert into MySQL', 'success',
                        f'{len(stocks_df)} stocks, {len(prices_df):,} rows inserted')
        print('  Data inserted.')
    except Exception as e:
        logger.end_step('Insert into MySQL', 'failure', str(e))
        logger.finish(False, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    # 4. Compute technical indicators
    print('\n[4/7] Computing technical indicators...')
    logger.start_step('Compute technical indicators')
    try:
        all_indicators = []
        for stock_id in range(1, len(stocks_df) + 1):
            stock_prices = db.get_stock_prices(stock_id)
            ind = compute_all_indicators(stock_prices)
            all_indicators.append(ind)
        all_indicators = pd.concat(all_indicators, ignore_index=True)
        db.insert_indicators(all_indicators)
        logger.end_step('Compute technical indicators', 'success',
                        f'{len(stocks_df)} stocks')
        print(f'  Computed indicators for {len(stocks_df)} stocks.')
    except Exception as e:
        logger.end_step('Compute technical indicators', 'failure', str(e))
        logger.finish(False, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    # 5. Portfolio analysis
    print('\n[5/7] Running portfolio analysis...')
    logger.start_step('Portfolio analysis')
    top_sharpe = 'N/A'
    try:
        prices_pivot = db.get_prices_with_symbols()
        prices_pivot = prices_pivot.pivot(index='trade_date', columns='symbol', values='close')
        daily_returns = compute_daily_returns(prices_pivot)

        ann_returns = annualized_return(daily_returns)
        ann_vol = annualized_volatility(daily_returns)
        sharpe = sharpe_ratio(daily_returns)

        print('  Top 5 by Sharpe ratio:')
        for sym in sharpe.nlargest(5).index:
            print(f'    {sym}: Sharpe={sharpe[sym]:.3f}, '
                  f'Return={ann_returns[sym]:.2%}, Vol={ann_vol[sym]:.2%}')

        ef_df = efficient_frontier(daily_returns)
        best = get_best_portfolios(ef_df)
        print(f'  Max Sharpe portfolio: ret={best["max_sharpe"]["return"]:.2%}, '
              f'vol={best["max_sharpe"]["volatility"]:.2%}')

        equal_weight_stats = portfolio_stats(daily_returns)
        print(f'  Equal-weight portfolio: ret={equal_weight_stats["annual_return"]:.2%}, '
              f'sharpe={equal_weight_stats["sharpe_ratio"]:.3f}')

        top_sharpe = sharpe.nlargest(1).index[0]
        logger.end_step('Portfolio analysis', 'success',
                        f'Top Sharpe: {top_sharpe} ({sharpe[top_sharpe]:.3f})')
    except Exception as e:
        logger.end_step('Portfolio analysis', 'failure', str(e))
        logger.finish(False, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    # 6. Strategy backtest
    print('\n[6/7] Running strategy backtest (sample stock)...')
    logger.start_step('Strategy backtest')
    try:
        sample_prices = db.get_stock_prices(1)
        sample_symbol = stocks_df.iloc[0]['symbol']
        strategy_df = dual_ma_strategy(sample_prices)
        strategy_metrics = compute_strategy_metrics(strategy_df)
        print(f'  {sample_symbol} Dual MA Strategy:')
        for k, v in strategy_metrics.items():
            print(f'    {k}: {v}')
        logger.end_step('Strategy backtest', 'success',
                        f'{sample_symbol}: ret={strategy_metrics["total_return"]}%, '
                        f'sharpe={strategy_metrics["sharpe_ratio"]}')
    except Exception as e:
        logger.end_step('Strategy backtest', 'failure', str(e))
        logger.finish(False, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    # 7. Generate charts
    print('\n[7/7] Generating visualizations...')
    logger.start_step('Generate visualizations')
    try:
        charts = generate_all_charts(db, 'output/charts')
        logger.end_step('Generate visualizations', 'success',
                        f'{len(charts)} charts generated')
    except Exception as e:
        logger.end_step('Generate visualizations', 'failure', str(e))
        logger.finish(False, error=str(e))
        print(f'  ERROR: {e}')
        return 1

    elapsed = time.time() - t0
    print(f'\n{"=" * 60}')
    print(f'  Pipeline complete in {elapsed:.1f}s')
    print(f'  Charts saved to output/charts/')
    print(f'{"=" * 60}')

    logger.finish(True, summary={
        'stocks': len(stocks_df),
        'price_rows': len(prices_df),
        'top_sharpe': top_sharpe,
        'charts': len(charts),
    })

    return 0


if __name__ == '__main__':
    sys.exit(main())
