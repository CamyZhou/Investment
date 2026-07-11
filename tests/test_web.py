"""Tests for web module."""

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from fastapi.testclient import TestClient

from src.web import app


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


class TestWebApp:
    """Tests for FastAPI web application."""

    def test_health_endpoint(self, client):
        """Health check should return healthy."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    @patch("src.web.get_top_funds")
    def test_index_page_loads(self, mock_get_funds, client):
        """Index page should return HTML."""
        mock_get_funds.return_value = [
            {"name": "Fund A", "code": "000001", "fund_type": "股票型",
             "return_1y": "25%", "nav": "2.50"},
        ]
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Fund A" in response.text
        assert "China Fund Top10" in response.text

    @patch("src.web.get_top_funds")
    def test_api_top_funds(self, mock_get_funds, client):
        """API endpoint should return JSON."""
        mock_get_funds.return_value = [
            {"code": "000001", "name": "Fund A", "return_1y": 0.25},
        ]
        response = client.get("/api/top")
        assert response.status_code == 200
        assert response.json()[0]["code"] == "000001"

    @patch("src.web.get_top_funds")
    def test_api_top_funds_custom_n(self, mock_get_funds, client):
        """API endpoint should respect top_n parameter."""
        mock_get_funds.return_value = []
        client.get("/api/top?top_n=5")
        mock_get_funds.assert_called_once_with(top_n=5)

    @patch("src.web.fetcher")
    def test_refresh_endpoint(self, mock_fetcher, client):
        """Refresh should clear cache."""
        response = client.post("/api/refresh")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
        mock_fetcher.invalidate_cache.assert_called_once()

    @patch("src.web.get_top_funds")
    def test_index_shows_error(self, mock_get_funds, client):
        """Index page should display errors gracefully."""
        mock_get_funds.side_effect = Exception("API unavailable")
        response = client.get("/")
        assert response.status_code == 200
        assert "API unavailable" in response.text

    @patch("src.web.get_top_funds")
    def test_api_returns_502_on_fetch_error(self, mock_get_funds, client):
        """API should return 502 on fetch errors."""
        from src.fund_analyzer import FundFetchError
        mock_get_funds.side_effect = FundFetchError("EastMoney down")
        response = client.get("/api/top")
        assert response.status_code == 502

    @patch("src.web.get_top_funds")
    def test_api_returns_500_on_import_error(self, mock_get_funds, client):
        """API should return 500 on import errors."""
        mock_get_funds.side_effect = ImportError("akshare not installed")
        response = client.get("/api/top")
        assert response.status_code == 500

    def test_index_page_structure(self, client):
        """Index page should have expected HTML elements."""
        with patch("src.web.get_top_funds", return_value=[]):
            response = client.get("/")
        assert "Refresh" in response.text
        assert "Force Refresh" in response.text

    @patch("src.web.get_top_funds")
    def test_api_returns_500_on_unknown_error(self, mock_get_funds, client):
        """API should return 500 on unexpected errors."""
        mock_get_funds.side_effect = RuntimeError("something unexpected")
        response = client.get("/api/top")
        assert response.status_code == 500
        assert "unexpected" in response.text
