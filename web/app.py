"""Stock Analysis Web Dashboard."""
import sys
import os
import json
import time
import traceback
from datetime import date

# Add project root to path so we can import src modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, jsonify, request, send_file
import pandas as pd

from src.db_manager import DatabaseManager
from src.data_generator import generate_stock_metadata, generate_price_data
from src.technical_indicators import compute_all_indicators
from src.portfolio_analysis import (
    compute_daily_returns, annualized_return, annualized_volatility,
    sharpe_ratio, correlation_matrix, efficient_frontier,
    get_best_portfolios, portfolio_stats,
)
from src.strategy_backtest import dual_ma_strategy, compute_strategy_metrics
from src.visualizations import (
    plot_price_with_ma, plot_macd_rsi, plot_correlation_heatmap,
    plot_efficient_frontier, plot_equity_curve, plot_sector_performance,
    plot_interactive_ohlcv, generate_all_charts,
)
from src.logger import RunLogger

app = Flask(__name__)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output')
CHART_DIR = os.path.join(OUTPUT_DIR, 'charts')


def get_db():
    try:
        db = DatabaseManager()
        db.create_tables()
        return db
    except Exception:
        return None


# ---- Page routes ----

@app.route('/')
def index():
    return render_template('overview.html', active_tab='overview')


@app.route('/overview')
def overview():
    return render_template('overview.html', active_tab='overview')


@app.route('/query')
def query():
    return render_template('query.html', active_tab='query')


@app.route('/analysis')
def analysis():
    return render_template('analysis.html', active_tab='analysis')


@app.route('/logs')
def logs():
    return render_template('logs.html', active_tab='logs')


# ---- API routes ----

@app.route('/api/overview')
def api_overview():
    db = get_db()
    if db is None:
        return jsonify({'error': 'MySQL not available', 'has_data': False})

    try:
        stocks = db.get_all_stocks()
        min_date, max_date = db.get_date_range()
        last_log = RunLogger.get_history(1)
        last_run = last_log[0] if last_log else None

        return jsonify({
            'has_data': True,
            'stock_count': len(stocks),
            'sectors': stocks['sector'].nunique(),
            'date_range': {'start': min_date, 'end': max_date},
            'last_run': last_run,
        })
    except Exception as e:
        return jsonify({'error': str(e), 'has_data': True})


@app.route('/api/date-range')
def api_date_range():
    db = get_db()
    if db is None:
        return jsonify({'error': 'MySQL not available'}), 500
    try:
        min_date, max_date = db.get_date_range()
        return jsonify({'start': min_date, 'end': max_date})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stocks')
def api_stocks():
    db = get_db()
    if db is None:
        return jsonify([])
    try:
        stocks = db.get_all_stocks()
        return jsonify(stocks.to_dict(orient='records'))
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/query-data', methods=['POST'])
def api_query_data():
    db = get_db()
    if db is None:
        return jsonify({'error': 'MySQL not available'}), 500

    data = request.get_json() or {}
    stock_id = data.get('stock_id', 1)
    start_date = data.get('start_date')
    end_date = data.get('end_date')

    try:
        if start_date and end_date:
            prices = db.get_stock_prices_range(stock_id, start_date, end_date)
            ind = db.get_indicators_range(stock_id, start_date, end_date)
        else:
            prices = db.get_stock_prices(stock_id)
            ind = db.get_indicators(stock_id)

        return jsonify({
            'prices': prices.to_dict(orient='records') if len(prices) > 0 else [],
            'indicators': ind.to_dict(orient='records') if len(ind) > 0 else [],
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/query-chart', methods=['POST'])
def api_query_chart():
    db = get_db()
    if db is None:
        return jsonify({'error': 'MySQL not available'}), 500

    data = request.get_json() or {}
    stock_id = data.get('stock_id', 1)
    start_date = data.get('start_date')
    end_date = data.get('end_date')

    try:
        stocks = db.get_all_stocks()
        symbol = stocks[stocks['id'] == stock_id].iloc[0]['symbol']

        if start_date and end_date:
            prices = db.get_stock_prices_range(stock_id, start_date, end_date)
            ind = db.get_indicators_range(stock_id, start_date, end_date)
        else:
            prices = db.get_stock_prices(stock_id)
            ind = db.get_indicators(stock_id)

        os.makedirs(CHART_DIR, exist_ok=True)
        path = plot_interactive_ohlcv(prices, ind, symbol, CHART_DIR)
        return jsonify({'chart_url': f'/static/charts/{os.path.basename(path)}'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/analysis-data')
def api_analysis_data():
    db = get_db()
    if db is None:
        return jsonify({'error': 'MySQL not available'}), 500

    try:
        stocks = db.get_all_stocks()
        prices_pivot = db.get_prices_with_symbols()
        prices_pivot = prices_pivot.pivot(index='trade_date', columns='symbol', values='close')
        returns = compute_daily_returns(prices_pivot)

        ann_ret = annualized_return(returns)
        ann_vol = annualized_volatility(returns)
        sharpe = sharpe_ratio(returns)

        ranking = []
        for sym in sharpe.sort_values(ascending=False).index:
            ranking.append({
                'symbol': sym,
                'sharpe': round(sharpe[sym], 4),
                'annual_return': round(ann_ret[sym], 4),
                'annual_volatility': round(ann_vol[sym], 4),
            })

        ef_df = efficient_frontier(returns)
        best = get_best_portfolios(ef_df)
        eq_stats = portfolio_stats(returns)

        sample_prices = db.get_stock_prices(1)
        strat_df = dual_ma_strategy(sample_prices)
        strat_metrics = compute_strategy_metrics(strat_df)

        return jsonify({
            'sharpe_ranking': ranking,
            'best_portfolio': {
                'max_sharpe': {
                    'return': round(best['max_sharpe']['return'], 4),
                    'volatility': round(best['max_sharpe']['volatility'], 4),
                    'sharpe': round(best['max_sharpe']['sharpe'], 4),
                },
                'min_volatility': {
                    'return': round(best['min_volatility']['return'], 4),
                    'volatility': round(best['min_volatility']['volatility'], 4),
                    'sharpe': round(best['min_volatility']['sharpe'], 4),
                },
            },
            'equal_weight': eq_stats,
            'backtest': strat_metrics,
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/analysis-charts')
def api_analysis_charts():
    db = get_db()
    if db is None:
        return jsonify({'error': 'MySQL not available'}), 500

    try:
        os.makedirs(CHART_DIR, exist_ok=True)

        prices_pivot = db.get_prices_with_symbols()
        prices_pivot = prices_pivot.pivot(index='trade_date', columns='symbol', values='close')
        returns = compute_daily_returns(prices_pivot)
        corr_df = correlation_matrix(returns)
        corr_path = plot_correlation_heatmap(corr_df, CHART_DIR)

        ef_df = efficient_frontier(returns)
        ef_path = plot_efficient_frontier(ef_df, db.get_all_stocks()['symbol'].tolist(), CHART_DIR)

        sample_prices = db.get_stock_prices(1)
        sample_symbol = db.get_all_stocks().iloc[0]['symbol']
        strat_df = dual_ma_strategy(sample_prices)
        metrics = compute_strategy_metrics(strat_df)
        eq_path = plot_equity_curve(strat_df, sample_symbol, metrics, CHART_DIR)

        return jsonify({
            'correlation_heatmap': f'/static/charts/{os.path.basename(corr_path)}',
            'efficient_frontier': f'/static/charts/{os.path.basename(ef_path)}',
            'equity_curve': f'/static/charts/{os.path.basename(eq_path)}',
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/logs')
def api_logs():
    limit = request.args.get('limit', 50, type=int)
    status_filter = request.args.get('status', '')

    logs = RunLogger.get_history(limit)
    if status_filter == 'success':
        logs = [r for r in logs if r['success']]
    elif status_filter == 'failure':
        logs = [r for r in logs if not r['success']]

    return jsonify(logs)


@app.route('/api/logs/<run_id>')
def api_log_detail(run_id):
    run = RunLogger.get_run(run_id)
    if run is None:
        return jsonify({'error': 'Run not found'}), 404
    return jsonify(run)


@app.route('/api/trigger-run', methods=['POST'])
def api_trigger_run():
    logger = RunLogger()

    try:
        db = DatabaseManager()
        db.create_tables()
    except Exception as e:
        logger.finish(False, error=str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

    end_date = date.today()
    start_date = end_date.replace(year=end_date.year - 5)
    run_seed = end_date.toordinal() // 2

    try:
        logger.start_step('Generate')
        stocks_df = generate_stock_metadata()
        prices_df = generate_price_data(stocks_df,
                                         start_date=start_date.isoformat(),
                                         end_date=end_date.isoformat(),
                                         seed=run_seed)
        logger.end_step('Generate', 'success', f'{len(stocks_df)} stocks, {len(prices_df):,} rows')

        logger.start_step('Insert')
        db.clear_all_data()
        db.insert_stocks(stocks_df)
        db.insert_prices(prices_df)
        logger.end_step('Insert', 'success')

        logger.start_step('Indicators')
        all_indicators = []
        for stock_id in range(1, len(stocks_df) + 1):
            stock_prices = db.get_stock_prices(stock_id)
            ind = compute_all_indicators(stock_prices)
            all_indicators.append(ind)
        all_indicators = pd.concat(all_indicators, ignore_index=True)
        db.insert_indicators(all_indicators)
        logger.end_step('Indicators', 'success', f'{len(stocks_df)} stocks')

        logger.start_step('Charts')
        charts = generate_all_charts(db, CHART_DIR)
        logger.end_step('Charts', 'success', f'{len(charts)} charts')

        record = logger.finish(True, summary={
            'stocks': len(stocks_df),
            'price_rows': len(prices_df),
            'charts': len(charts),
        })
        return jsonify({'success': True, 'run': record})
    except Exception as e:
        logger.finish(False, error=str(e))
        return jsonify({'success': False, 'error': str(e), 'run_id': logger.run_id}), 500


@app.route('/static/charts/<path:filename>')
def serve_chart(filename):
    return send_file(os.path.join(CHART_DIR, filename))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8088, debug=True)
