// Stock Analysis Dashboard Scripts

// --- Overview Tab ---

async function loadOverview() {
    try {
        const resp = await fetch('/api/overview');
        const data = await resp.json();

        if (data.error && !data.has_data) {
            document.getElementById('pipeline-status').innerHTML =
                '<span class="status-badge badge-danger">MySQL 不可用</span>';
            return;
        }

        // Pipeline status from last run
        const statusEl = document.getElementById('pipeline-status');
        if (data.last_run) {
            const run = data.last_run;
            const cls = run.success ? 'badge-success' : 'badge-danger';
            const text = run.success ? '成功' : '失败';
            statusEl.innerHTML = `<span class="status-badge ${cls}">${text}</span>`;
            document.getElementById('pipeline-time').textContent =
                `${run.start_time} 耗时 ${run.total_duration_s}s`;
        } else {
            statusEl.innerHTML = '<span class="status-badge badge-gray">无记录</span>';
        }

        document.getElementById('stock-count').textContent = data.stock_count || '-';
        document.getElementById('sector-count').textContent = data.sectors || '-';
        if (data.date_range) {
            document.getElementById('date-range').textContent =
                `${data.date_range.start} ~ ${data.date_range.end}`;
        }

        if (data.last_run) {
            const run = data.last_run;
            const steps = run.steps ? run.steps.map(s =>
                `<li>${s.name}: ${s.status === 'success' ? '✓' : '✗'} (${s.duration_s}s)</li>`
            ).join('') : '';
            document.getElementById('last-run-info').innerHTML = `
                <p>时间: ${run.start_time}</p>
                <p>耗时: ${run.total_duration_s}s</p>
                <p>状态: ${run.success ? '成功' : '失败'}</p>
                ${run.error ? `<p class="text-muted" style="color:var(--danger)">错误: ${run.error}</p>` : ''}
                <details style="margin-top:8px"><summary>步骤详情</summary><ul>${steps}</ul></details>
            `;
        }
    } catch (err) {
        console.error('loadOverview error:', err);
    }
}

// --- Trigger Pipeline Run ---

async function triggerRun() {
    const btn = document.getElementById('trigger-run-btn');
    const progress = document.getElementById('run-progress');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>运行中...';
    progress.style.display = 'block';

    try {
        const resp = await fetch('/api/trigger-run', { method: 'POST' });
        const data = await resp.json();
        progress.style.display = 'none';
        btn.disabled = false;
        btn.textContent = '运行 Pipeline';

        if (data.success) {
            alert('Pipeline 运行成功！耗时 ' + data.run.total_duration_s + 's');
        } else {
            alert('Pipeline 运行失败: ' + (data.error || '未知错误'));
        }
        loadOverview();
    } catch (err) {
        progress.style.display = 'none';
        btn.disabled = false;
        btn.textContent = '运行 Pipeline';
        alert('请求失败: ' + err.message);
    }
}

// --- Query Tab ---

async function loadQueryFilters() {
    try {
        const [stocksResp, dateResp] = await Promise.all([
            fetch('/api/stocks'),
            fetch('/api/date-range'),
        ]);
        const stocks = await stocksResp.json();
        const dr = await dateResp.json();

        const sel = document.getElementById('stock-select');
        sel.innerHTML = stocks.map(s =>
            `<option value="${s.id}">${s.symbol} - ${s.name} (${s.sector})</option>`
        ).join('');

        if (dr.start) {
            document.getElementById('start-date').value = dr.start;
            document.getElementById('end-date').value = dr.end;
        }
    } catch (err) {
        console.error('loadQueryFilters error:', err);
    }
}

async function queryData() {
    const stockId = parseInt(document.getElementById('stock-select').value) || 1;
    const startDate = document.getElementById('start-date').value;
    const endDate = document.getElementById('end-date').value;

    document.getElementById('query-empty').style.display = 'none';

    try {
        // Fetch data
        const dataResp = await fetch('/api/query-data', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_id: stockId, start_date: startDate, end_date: endDate }),
        });
        const data = await dataResp.json();

        if (data.error) {
            alert('查询失败: ' + data.error);
            return;
        }

        // Populate table
        const tbody = document.querySelector('#query-table tbody');
        tbody.innerHTML = data.prices.slice(-200).map(p => `
            <tr>
                <td>${p.trade_date}</td>
                <td>${p.open}</td>
                <td>${p.high}</td>
                <td>${p.low}</td>
                <td>${p.close}</td>
                <td>${p.volume.toLocaleString()}</td>
            </tr>
        `).join('');
        document.getElementById('query-table-container').style.display = 'block';

        // Fetch chart
        const chartResp = await fetch('/api/query-chart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_id: stockId, start_date: startDate, end_date: endDate }),
        });
        const chartData = await chartResp.json();

        if (chartData.chart_url) {
            document.getElementById('chart-iframe').src = chartData.chart_url;
            document.getElementById('query-chart-container').style.display = 'block';
        }
    } catch (err) {
        alert('查询失败: ' + err.message);
    }
}

function downloadCSV() {
    const table = document.getElementById('query-table');
    if (!table || table.querySelector('tbody').children.length === 0) return;

    let csv = 'Date,Open,High,Low,Close,Volume\n';
    table.querySelectorAll('tbody tr').forEach(row => {
        const cells = row.querySelectorAll('td');
        csv += Array.from(cells).map(c => c.textContent).join(',') + '\n';
    });

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'stock_data.csv';
    a.click();
    URL.revokeObjectURL(url);
}

// --- Analysis Tab ---

async function loadAnalysis() {
    try {
        const resp = await fetch('/api/analysis-data');
        const data = await resp.json();

        if (data.error) {
            console.error('loadAnalysis error:', data.error);
            return;
        }

        // Sharpe ranking
        const tbody = document.querySelector('#sharpe-table tbody');
        tbody.innerHTML = data.sharpe_ranking.map((r, i) => `
            <tr>
                <td>${i + 1}</td>
                <td><strong>${r.symbol}</strong></td>
                <td>${r.sharpe}</td>
                <td>${(r.annual_return * 100).toFixed(2)}%</td>
                <td>${(r.annual_volatility * 100).toFixed(2)}%</td>
            </tr>
        `).join('');

        // Best portfolio
        const bp = data.best_portfolio;
        document.getElementById('max-sr-ret').textContent = (bp.max_sharpe.return * 100).toFixed(2) + '%';
        document.getElementById('max-sr-vol').textContent = (bp.max_sharpe.volatility * 100).toFixed(2) + '%';
        document.getElementById('max-sr-sharpe').textContent = bp.max_sharpe.sharpe.toFixed(4);
        document.getElementById('min-vol-ret').textContent = (bp.min_volatility.return * 100).toFixed(2) + '%';
        document.getElementById('min-vol-vol').textContent = (bp.min_volatility.volatility * 100).toFixed(2) + '%';
        document.getElementById('min-vol-sharpe').textContent = bp.min_volatility.sharpe.toFixed(4);

        const ew = data.equal_weight;
        document.getElementById('ew-ret').textContent = (ew.annual_return * 100).toFixed(2) + '%';
        document.getElementById('ew-vol').textContent = (ew.annual_volatility * 100).toFixed(2) + '%';
        document.getElementById('ew-sharpe').textContent = ew.sharpe_ratio.toFixed(4);

        // Backtest
        const btBody = document.querySelector('#backtest-table tbody');
        const bt = data.backtest;
        const labels = {
            total_return: '策略收益', market_return: '市场收益', excess_return: '超额收益',
            max_drawdown: '最大回撤', sharpe_ratio: 'Sharpe', market_sharpe: '市场 Sharpe',
            win_rate: '胜率', total_trades: '交易次数',
        };
        btBody.innerHTML = Object.entries(labels).map(([k, label]) => `
            <tr><td>${label}</td><td>${bt[k] !== undefined ? (typeof bt[k] === 'number' ? bt[k].toLocaleString() : bt[k]) : '-'}</td></tr>
        `).join('');

        // Load charts
        loadAnalysisCharts();
    } catch (err) {
        console.error('loadAnalysis error:', err);
    }
}

async function loadAnalysisCharts() {
    try {
        const resp = await fetch('/api/analysis-charts');
        const data = await resp.json();

        if (data.correlation_heatmap) {
            document.getElementById('corr-img').src = data.correlation_heatmap;
            document.getElementById('corr-img').style.display = 'block';
            document.querySelector('#corr-img').nextElementSibling.style.display = 'none';
        }
        if (data.efficient_frontier) {
            document.getElementById('ef-iframe').src = data.efficient_frontier;
            document.getElementById('ef-iframe').style.display = 'block';
            document.querySelector('#ef-iframe').nextElementSibling.style.display = 'none';
        }
        if (data.equity_curve) {
            document.getElementById('equity-img').src = data.equity_curve;
            document.getElementById('equity-img').style.display = 'block';
            document.querySelector('#equity-img').nextElementSibling.style.display = 'none';
        }
    } catch (err) {
        console.error('loadAnalysisCharts error:', err);
    }
}

// --- Logs Tab ---

async function loadLogs() {
    const filter = document.getElementById('log-status-filter')?.value || '';
    try {
        const resp = await fetch(`/api/logs?limit=50&status=${filter}`);
        const logs = await resp.json();

        if (!Array.isArray(logs) || logs.length === 0) {
            document.getElementById('logs-container').innerHTML =
                '<p class="text-muted">暂无运行记录</p>';
            return;
        }

        document.getElementById('logs-container').innerHTML = logs.map(run => `
            <div class="log-entry" data-run-id="${run.run_id}">
                <div class="log-entry-header" onclick="toggleLogEntry(this)">
                    <span class="log-entry-time">${run.start_time}</span>
                    <span class="status-badge ${run.success ? 'badge-success' : 'badge-danger'}">
                        ${run.success ? '成功' : '失败'}
                    </span>
                    <span class="log-entry-duration">${run.total_duration_s}s</span>
                    <span class="log-entry-summary">
                        ${run.summary ? Object.entries(run.summary).map(([k,v]) => `${k}: ${v}`).join(', ') : ''}
                    </span>
                </div>
                <div class="log-entry-detail">
                    <div class="log-steps">
                        ${(run.steps || []).map(s => `
                            <div class="log-step">
                                <span class="log-step-name">${s.name}</span>
                                <span class="log-step-status ${s.status}">${s.status === 'success' ? '✓' : '✗'}</span>
                                <span class="log-step-duration">${s.duration_s}s</span>
                            </div>
                        `).join('')}
                    </div>
                    ${run.error ? `<div class="log-error">${run.error}</div>` : ''}
                </div>
            </div>
        `).join('');
    } catch (err) {
        console.error('loadLogs error:', err);
    }
}

function toggleLogEntry(header) {
    const entry = header.parentElement;
    entry.classList.toggle('open');
}

// --- Init on page load ---

document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;

    if (path === '/' || path === '/overview') {
        loadOverview();
        const btn = document.getElementById('trigger-run-btn');
        if (btn) btn.addEventListener('click', triggerRun);
    }

    if (path === '/query') {
        loadQueryFilters();
        document.getElementById('query-btn').addEventListener('click', queryData);
        document.getElementById('download-csv-btn').addEventListener('click', downloadCSV);
    }

    if (path === '/analysis') {
        loadAnalysis();
        const regenBtn = document.getElementById('regenerate-charts-btn');
        if (regenBtn) regenBtn.addEventListener('click', loadAnalysisCharts);
    }

    if (path === '/logs') {
        loadLogs();
        const filter = document.getElementById('log-status-filter');
        if (filter) filter.addEventListener('change', loadLogs);
    }
});
