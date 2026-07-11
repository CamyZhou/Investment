# China Fund Top10
#
# A Python web application that fetches Chinese public fund data,
# calculates 1-year returns, and displays the top 10 performers.
#
# Built with: Python + FastAPI + AKShare
# Tools: pytest (95%+ coverage), bandit (security), GitHub Actions (CI)

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the web app
uvicorn src.web:app --reload

# Open in browser
open http://127.0.0.1:8000

# Run tests with coverage
pytest --cov=src --cov-report=html tests/

# Security scan
bandit -r src/
```

## Project Structure

```
china-fund-top10/
├── src/
│   ├── __init__.py
│   ├── fund_analyzer.py   # Core logic
│   ├── config.py           # Configuration
│   └── web.py              # FastAPI web app
├── tests/
│   ├── __init__.py
│   ├── test_fund_analyzer.py
│   └── test_web.py
├── .github/workflows/
│   └── ci.yml              # GitHub Actions
├── requirements.txt
├── Makefile
├── pyproject.toml
└── README.md
```

## Features

- 📊 Fetch top 10 best-performing Chinese funds over the past year
- 🌐 Web-based dashboard (auto-refresh)
- 🧪 95%+ unit test coverage
- 🔒 Security scanning (bandit + safety)
- 🚀 GitHub Actions CI
- 📅 Daily refresh via cron/scheduler
