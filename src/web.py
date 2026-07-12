"""
Web API for China Fund Top10 Weekly.
Instant-loading dashboard with async data fetching.
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from src.config import config
from src.fund_analyzer import FundFetcher, FundFetchError, get_top_funds

logger = logging.getLogger(__name__)

app = FastAPI(
    title=config.title,
    description=config.description,
    version=config.version,
)

fetcher = FundFetcher()


# ── Routes ───────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PAGE


@app.get("/api/top")
async def api_top_funds(top_n: int = 10):
    """Return top 10 funds sorted by 1-week return. May be slow (~20-30s)."""
    try:
        return get_top_funds(top_n=top_n)
    except ImportError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except FundFetchError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {e}")


@app.get("/api/fund/{code}/trend")
async def fund_trend(code: str):
    try:
        return {"code": code, "trend": fetcher.get_fund_trend(code)}
    except Exception as e:
        return {"code": code, "trend": [], "error": str(e)}


@app.get("/api/fund/{code}/company")
async def fund_company(code: str):
    try:
        return {"code": code, "company": fetcher.get_fund_company(code)}
    except Exception:
        return {"code": code, "company": "N/A"}


@app.post("/api/refresh")
async def refresh_data():
    fetcher.invalidate_cache()
    return {"status": "ok", "message": "Cache cleared"}


@app.get("/health")
async def health():
    return {"status": "healthy", "version": config.version}


# ── Static HTML ──────────────────────────────────────────────────────────

HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>China Fund Top10 Weekly</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
  <style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans SC",sans-serif;background:#f5f5f7;color:#1d1d1f;padding:1.5rem}
.ct{max-width:1400px;margin:0 auto}
.hd h1{font-size:1.8rem;font-weight:700}
.hd .sub{color:#86868b;font-size:.9rem;margin-top:.2rem}
.dsb{background:#e8f4fd;border:1px solid #b6d4fe;border-radius:10px;padding:.8rem 1.2rem;margin-bottom:1.5rem;font-size:.85rem;color:#055160;display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
.sb{display:inline-flex;align-items:center;gap:.4rem;background:white;padding:4px 12px;border-radius:6px;border:1px solid #b6d4fe;font-size:.82rem}
.tw{background:white;border-radius:14px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.06);margin-bottom:1rem}
table{width:100%;border-collapse:collapse}
th{background:#f8f9fa;padding:12px 10px;text-align:left;font-weight:600;font-size:.78rem;color:#6c757d;text-transform:uppercase;letter-spacing:.04em;border-bottom:2px solid #e9ecef;white-space:nowrap}
td{padding:12px 10px;border-top:1px solid #f0f0f0;font-size:.9rem}
.cr{cursor:pointer;transition:background .15s}
.cr:hover{background:#f0f7ff}
.meta{display:flex;gap:.3rem;margin-top:.3rem;flex-wrap:wrap}
.pill{display:inline-block;padding:1px 7px;border-radius:4px;font-size:.7rem;background:#f0f0f5;color:#6c757d}
.pb{background:#e8f4fd;color:#055160}
.nc{font-weight:600;color:#0071e3}
.ret{font-weight:600;white-space:nowrap}
.ret.up{color:#e74c3c}
.ret.dn{color:#27ae60}
.sc{text-align:center}.cht td{padding:0}
.tc{padding:1rem 1.5rem 1.2rem;background:#fafbfc}
.th{display:flex;align-items:center;gap:.6rem;margin-bottom:.8rem;font-size:.9rem}
.ts{font-size:.78rem;color:#86868b}
.tl{font-size:.78rem;color:#6c757d;margin-left:auto}
.tcv{width:100%!important;height:160px!important}
.spn{text-align:center;padding:1rem;color:#86868b}
.ac{display:flex;gap:.8rem;margin:1rem 0;flex-wrap:wrap}
.btn{padding:9px 20px;border:none;border-radius:8px;font-size:.88rem;cursor:pointer;font-weight:500}
.bp{background:#0071e3;color:white}
.bp:hover{background:#0060c3}
.bs{background:#e8e8ed;color:#1d1d1f}
.bs:hover{background:#d1d1d6}
.ft{margin-top:2rem;padding:1.2rem;text-align:center;color:#86868b;font-size:.8rem;border-top:1px solid #eee}
.lu{font-size:.85rem;color:#86868b;margin-bottom:1rem;padding:1rem;border-radius:8px;background:#fff3cd}
@media(max-width:768px){.tw{overflow-x:auto}}
  </style>
</head>
<body>
<div class="ct">
  <div class="hd">
    <h1>📊 China Fund Top10 Weekly</h1>
    <div class="sub">Top 10 Chinese funds · sorted by 1-week return</div>
  </div>

  <div class="dsb">
    <span class="sb">🇨🇳 EastMoney (东方财富)</span>
    <span class="sb">📈 AKShare API</span>
    <span class="sb">📉 NAV History</span>
    <span style="margin-left:auto;font-size:.82rem;">Sort: <strong>1W</strong> ↓</span>
  </div>

  <div class="lu" id="lu">⏳ Loading fund data from EastMoney... <span id="timer">0s</span></div>

  <div class="ac">
    <button class="btn bp" onclick="location.reload()">🔄 Refresh Page</button>
    <button class="btn bs" onclick="doRefresh()">📡 Force Refresh API</button>
    <button class="btn bs" onclick="expandAll()">📈 Expand All Charts</button>
  </div>

  <div class="tw">
    <table>
      <thead><tr>
        <th>#</th><th>Fund</th>
        <th>1W</th><th>1M</th><th>3M</th><th>6M</th><th>1Y</th>
        <th>NAV</th><th>Trend</th>
      </tr></thead>
      <tbody id="tbody">
        <tr><td colspan="9" style="text-align:center;padding:2rem;color:#86868b;">
          <div style="font-size:1.2rem;margin-bottom:.5rem;">⏳ Loading...</div>
          <div>Fetching data from EastMoney (may take 20-60s)</div>
        </td></tr>
      </tbody>
    </table>
  </div>

  <div class="tw" style="padding:1.5rem;">
    <h3 style="margin-bottom:.8rem;">📖 How This Works</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem;font-size:.85rem;color:#495057;">
      <div><strong>📊 Data Source</strong><p style="color:#86868b;margin-top:.3rem;">Real-time fund data from <strong>EastMoney (东方财富)</strong> via AKShare. Includes NAV, returns for 1W/1M/3M/6M/1Y.</p></div>
      <div><strong>📈 Trend Chart</strong><p style="color:#86868b;margin-top:.3rem;">Click any fund row to load the 1-year NAV trend chart. Data from EastMoney's NAV history API.</p></div>
      <div><strong>🏢 Fund Company</strong><p style="color:#86868b;margin-top:.3rem;">Management company info available via the Fund Manager Registry.</p></div>
      <div><strong>⚠️ Disclaimer</strong><p style="color:#86868b;margin-top:.3rem;">For reference only. Not financial advice. Past performance does not guarantee future results.</p></div>
    </div>
  </div>

  <div class="ft">
    <p><a href="https://akshare.akfamily.xyz" target="_blank">AKShare</a> · <a href="https://www.eastmoney.com" target="_blank">EastMoney</a> · FastAPI · Chart.js · v2.0.0</p>
  </div>
</div>

<script>
const FUNDS = [];
let TIMEOUT = null;
let elapsed = 0;

// ── Timer ────────────────────────────────────────────────────────────────
function startTimer() {
  const el = document.getElementById('timer');
  TIMEOUT = setInterval(() => {
    elapsed++;
    el.textContent = elapsed + 's';
    if (elapsed > 120) {
      el.textContent = elapsed + 's (taking long - EastMoney may be slow)';
    }
  }, 1000);
}
startTimer();

// ── Load data ────────────────────────────────────────────────────────────
function loadData() {
  const lu = document.getElementById('lu');
  fetch('/api/top')
    .then(r => {
      if (!r.ok) throw new Error(r.statusText + ' (' + r.status + ')');
      return r.json();
    })
    .then(data => {
      clearInterval(TIMEOUT);
      renderTable(data);
      FUNDS.length = 0;
      FUNDS.push(...data);
      lu.className = 'lu';
      lu.style.background = '#d4edda';
      lu.innerHTML = '✅ Data loaded in ' + elapsed + 's · Click any fund row to see 1-year NAV trend';
      loadSparklines(data);
    })
    .catch(err => {
      clearInterval(TIMEOUT);
      document.getElementById('tbody').innerHTML =
        '<tr><td colspan="9" style="text-align:center;padding:2rem;">'
        + '<div style="color:#e74c3c;font-size:1.2rem;margin-bottom:.5rem;">⚠️ Error loading data</div>'
        + '<div style="color:#86868b;">' + err.message + '</div>'
        + '<button class="btn bp" style="margin-top:1rem;" onclick="loadData()">🔄 Retry</button>'
        + '</td></tr>';
      lu.style.background = '#f8d7da';
      lu.innerHTML = '❌ Failed after ' + elapsed + 's. <a href="#" onclick="location.reload()">Refresh page</a> to retry.';
    });
}

// ── Render table ─────────────────────────────────────────────────────────
function renderTable(data) {
  const tbody = document.getElementById('tbody');
  if (!data || data.length === 0) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;padding:2rem;color:#86868b;">No data</td></tr>';
    return;
  }
  let html = '';
  data.forEach((f, i) => {
    const idx = i + 1;
    const code = f.code || f['\u57fa\u91d1\u4ee3\u7801'] || '';
    const name = f.name || f['\u57fa\u91d1\u7b80\u79f0'] || 'N/A';
    const nav = f.nav || f['\u5355\u4f4d\u51c0\u503c'] || '-';

    // Period returns: \u8fd11\u5468=近1周, \u8fd11\u6708=近1月, \u8fd13\u6708=近3月, \u8fd16\u6708=近6月, \u8fd11\u5e74=近1年
    const periods = ['\u8fd11\u5468','\u8fd11\u6708','\u8fd13\u6708','\u8fd16\u6708','\u8fd11\u5e74'];
    let phtml = '';
    periods.forEach(p => {
      let v = f[p];
      if (v == null || v === '') { phtml += '<td>-</td>'; return; }
      const n = parseFloat(v);
      if (isNaN(n)) { phtml += '<td>' + v + '</td>'; return; }
      phtml += '<td class="ret ' + (n >= 0 ? 'up' : 'dn') + '">' + (n > 0 ? '+' : '') + n.toFixed(2) + '%</td>';
    });

    html += '<tr onclick="toggleChart(' + idx + ')" class="cr">'
      + '<td>' + idx + '</td>'
      + '<td><strong>' + esc(name) + '</strong><div class="meta"><span class="pill">' + esc(code) + '</span></div></td>'
      + phtml
      + '<td class="nc">' + nav + '</td>'
      + '<td class="sc"><canvas id="spk-' + idx + '" width="100" height="24"></canvas></td></tr>'
      + '<tr id="cr-' + idx + '" class="cht" style="display:none;"><td colspan="9"><div class="tc">'
      + '<div class="th"><strong>' + esc(name) + '</strong> (' + esc(code) + ') <span class="ts">NAV - Past Year</span>'
      + '<span id="tl-' + idx + '" class="tl">Loading...</span></div>'
      + '<div id="trw-' + idx + '" style="display:none;"><canvas id="tr-' + idx + '" class="tcv"></canvas></div>'
      + '<div id="trl-' + idx + '" class="spn">⏳ Loading...</div></div></td></tr>';
  });
  tbody.innerHTML = html;
}

function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

// ── Sparklines ──────────────────────────────────────────────────────────
const COLORS = { p: '#e74c3c', n: '#27ae60' };
function loadSparklines(data) {
  data.forEach((f, i) => {
    const idx = i + 1;
    if (!f.code) return;
    fetch('/api/fund/' + f.code + '/trend')
      .then(r => r.json())
      .then(d => {
        if (d.trend && d.trend.length > 1) {
          drawSpark('spk-' + idx, d.trend);
          FUNDS[idx-1]._trend = d.trend;
        }
      })
      .catch(() => {});
  });
}
function drawSpark(id, data) {
  const c = document.getElementById(id);
  if (!c) return;
  const vals = data.map(d => d.nav).filter(v => v != null);
  if (vals.length < 2) return;
  const color = vals[vals.length-1] >= vals[0] ? COLORS.p : COLORS.n;
  try { new Chart(c, { type: 'line', data: { labels: vals, datasets: [{ data: vals, borderColor: color, borderWidth: 1.5, pointRadius: 0, tension: 0.2 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { enabled: false } }, scales: { x: { display: false }, y: { display: false } }, animation: false } }); } catch(e) {}
}

// ── Expanded trend chart ────────────────────────────────────────────────
const chartCache = {};
function toggleChart(id) {
  const row = document.getElementById('cr-' + id);
  if (!row) return;
  const vis = row.style.display !== 'none';
  row.style.display = vis ? 'none' : 'table-row';
  if (!vis) loadTrend(id);
}
function loadTrend(id) {
  if (chartCache[id]) return;
  const fund = FUNDS[id - 1];
  if (!fund) return;
  const el = { load: document.getElementById('trl-' + id), wrap: document.getElementById('trw-' + id), label: document.getElementById('tl-' + id) };
  if (fund._trend && fund._trend.length > 0) {
    el.load.style.display = 'none'; el.wrap.style.display = 'block';
    renderChart(id, fund._trend);
    el.label.textContent = fund._trend.length + ' pts';
    return;
  }
  fetch('/api/fund/' + fund.code + '/trend')
    .then(r => r.json())
    .then(d => {
      el.load.style.display = 'none';
      if (d.trend && d.trend.length > 1) { el.wrap.style.display = 'block'; renderChart(id, d.trend); fund._trend = d.trend; el.label.textContent = d.trend.length + ' pts'; }
      else el.label.textContent = 'No trend data';
    })
    .catch(() => { el.load.style.display = 'none'; el.label.textContent = 'Failed'; });
}
function renderChart(id, data) {
  const c = document.getElementById('tr-' + id);
  if (!c || chartCache[id]) return;
  const labels = data.map(d => d.date), values = data.map(d => d.nav);
  chartCache[id] = new Chart(c, {
    type: 'line', data: { labels, datasets: [{ label: 'NAV', data: values, borderColor: '#0071e3', backgroundColor: 'rgba(0,113,227,0.08)', fill: true, borderWidth: 2, pointRadius: 2, pointHoverRadius: 5, tension: 0.15 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { backgroundColor: 'rgba(0,0,0,0.8)', callbacks: { label: ctx => 'NAV: ' + ctx.parsed.y.toFixed(4) } } }, scales: { x: { grid: { color: '#e9ecef' }, ticks: { font: { size: 10 }, maxTicksLimit: 10 } }, y: { grid: { color: '#e9ecef' }, ticks: { font: { size: 10 } } } } }
  });
}

function expandAll() {
  FUNDS.forEach((_, i) => { const id = i + 1; const row = document.getElementById('cr-' + id); if (row && row.style.display === 'none') { row.style.display = 'table-row'; loadTrend(id); } });
}
function doRefresh() { fetch('/api/refresh', {method:'POST'}).then(() => { location.reload(); }); }

// ── Start ────────────────────────────────────────────────────────────────
loadData();
</script>
</body>
</html>"""
