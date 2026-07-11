"""FastAPI web application for China Fund Top10."""

from typing import Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from src.config import config
from src.fund_analyzer import FundFetcher, FundFetchError, get_top_funds

app = FastAPI(
    title=config.title,
    description=config.description,
    version=config.version,
)

fetcher = FundFetcher()


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    """Render the main dashboard page."""
    try:
        funds = get_top_funds()
    except Exception as e:
        funds = []
        error_msg = str(e)
    else:
        error_msg = None

    return _render_html(funds, error_msg)


@app.get("/api/top", response_model=List[Dict])
async def api_top_funds(top_n: int = 10):
    """API endpoint returning top funds as JSON."""
    try:
        return get_top_funds(top_n=top_n)
    except ImportError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except FundFetchError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {e}")


@app.post("/api/refresh")
async def refresh_data():
    """Invalidate cache and force a fresh fetch."""
    fetcher.invalidate_cache()
    return {"status": "ok", "message": "Cache cleared, next request will refetch"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


def _render_html(funds: List[Dict], error: str = None) -> str:
    """Render the fund dashboard HTML page."""
    rows = ""
    if error:
        rows = f'<tr><td colspan="5" class="error">⚠️ Error: {error}</td></tr>'
    elif not funds:
        rows = '<tr><td colspan="5">No data available. Try refreshing.</td></tr>'
    else:
        for i, fund in enumerate(funds[:10], 1):
            name = fund.get("name", fund.get("基金简称", "N/A"))
            code = fund.get("code", fund.get("基金代码", "N/A"))
            fund_type = fund.get("fund_type", fund.get("基金类型", ""))
            return_1y = fund.get("return_1y", fund.get("近1年", "N/A"))
            nav = fund.get("nav", fund.get("最新净值", "N/A"))

            rows += (
                f"<tr>"
                f"<td>{i}</td>"
                f"<td><strong>{name}</strong><br><small>{code}</small></td>"
                f"<td>{fund_type}</td>"
                f"<td class='return'>{return_1y}</td>"
                f"<td>{nav}</td>"
                f"</tr>"
            )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{config.title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f5f5f7;
            color: #1d1d1f;
            padding: 2rem;
            max-width: 960px;
            margin: 0 auto;
        }}
        h1 {{ font-size: 2rem; font-weight: 600; margin-bottom: 0.5rem; }}
        .subtitle {{ color: #86868b; margin-bottom: 2rem; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }}
        th {{
            background: #f5f5f7;
            padding: 12px 16px;
            text-align: left;
            font-weight: 600;
            font-size: 0.85rem;
            color: #86868b;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        td {{ padding: 14px 16px; border-top: 1px solid #eee; font-size: 0.95rem; }}
        tr:hover {{ background: #f9f9fb; }}
        .return {{ color: #e74c3c; font-weight: 600; }}
        .return.positive {{ color: #27ae60; }}
        .error {{ color: #e74c3c; padding: 20px; text-align: center; }}
        .actions {{ margin-top: 1.5rem; display: flex; gap: 1rem; }}
        button {{
            padding: 10px 20px;
            border: none;
            border-radius: 8px;
            font-size: 0.9rem;
            cursor: pointer;
            background: #0071e3;
            color: white;
            font-weight: 500;
            transition: background 0.2s;
        }}
        button:hover {{ background: #0060c3; }}
        button.secondary {{
            background: #e8e8ed;
            color: #1d1d1f;
        }}
        button.secondary:hover {{ background: #d1d1d6; }}
        .footer {{ margin-top: 2rem; color: #86868b; font-size: 0.8rem; text-align: center; }}
        .badge {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            background: #e8e8ed;
        }}
    </style>
</head>
<body>
    <h1>📊 {config.title}</h1>
    <p class="subtitle">{config.description} · <span class="badge" id="updateTime">Loading...</span></p>

    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>Fund</th>
                <th>Type</th>
                <th>1Y Return</th>
                <th>NAV</th>
            </tr>
        </thead>
        <tbody>
            {rows}
        </tbody>
    </table>

    <div class="actions">
        <button onclick="window.location.reload()">🔄 Refresh</button>
        <button class="secondary" onclick="fetch('/api/refresh', {{method:'POST'}}).then(()=>location.reload())">📡 Force Refresh</button>
    </div>

    <div class="footer">
        Data source: EastMoney · Powered by AKShare · FastAPI · {config.version}
    </div>

    <script>
        document.getElementById('updateTime').textContent =
            'Updated: ' + new Date().toLocaleString('zh-CN');
    </script>
</body>
</html>"""
