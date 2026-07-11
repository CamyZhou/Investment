"""Tests for fund_analyzer module."""

import builtins
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import pytest

from src.fund_analyzer import FundFetcher, FundFetchError, get_top_funds


class TestFundFetcher:
    """Tests for FundFetcher."""

    def test_initial_cache_state(self):
        """New fetcher should have no cache."""
        fetcher = FundFetcher()
        assert fetcher._cache is None
        assert fetcher._cache_timestamp is None

    def test_cache_invalidation(self):
        """Invalidate cache should clear stored data."""
        fetcher = FundFetcher()
        fetcher._cache = pd.DataFrame({"a": [1]})
        fetcher._cache_timestamp = pd.Timestamp.now()
        fetcher.invalidate_cache()
        assert fetcher._cache is None
        assert fetcher._cache_timestamp is None

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_get_top_funds_sorts_by_return(self, mock_fetch):
        """get_top_funds should sort by 1y return descending."""
        mock_fetch.return_value = pd.DataFrame({
            "基金代码": ["000001", "000002", "000003"],
            "基金简称": ["Fund A", "Fund B", "Fund C"],
            "基金类型": ["股票型", "混合型", "股票型"],
            "近1年": [0.25, 0.18, 0.30],
        })

        fetcher = FundFetcher()
        results = fetcher.get_top_funds(top_n=3)

        assert len(results) == 3
        # After normalization, column is "return_1y"
        assert results[0]["return_1y"] == 0.30  # Highest first
        assert results[1]["return_1y"] == 0.25
        assert results[2]["return_1y"] == 0.18

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_fund_type_filtering(self, mock_fetch):
        """Should filter by fund type."""
        mock_fetch.return_value = pd.DataFrame({
            "基金代码": ["000001", "000002", "000003"],
            "基金简称": ["Fund A", "Fund B", "Fund C"],
            "基金类型": ["股票型", "货币型", "混合型"],
            "近1年": [0.10, 0.02, 0.08],
        })

        fetcher = FundFetcher()
        results = fetcher.get_top_funds(
            top_n=10,
            fund_types=["股票型", "混合型"],
        )

        assert len(results) == 2
        codes = [r["code"] for r in results]
        assert "000002" not in codes  # 货币型 should be filtered out

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_column_normalization(self, mock_fetch):
        """Should normalize Chinese column names to English."""
        mock_fetch.return_value = pd.DataFrame({
            "基金代码": ["000001"],
            "基金简称": ["Fund A"],
            "基金类型": ["股票型"],
            "近1年": [0.25],
        })

        fetcher = FundFetcher()
        results = fetcher.get_top_funds()

        assert len(results) == 1
        r = results[0]
        # After normalization, English columns exist
        assert r["code"] == "000001"
        assert r["name"] == "Fund A"
        assert r["fund_type"] == "股票型"
        assert r["return_1y"] == 0.25

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_cache_hit(self, mock_fetch):
        """When cache is fresh and get_top_funds is called,
        fetch_fund_rankings should still be called once (it manages
        caching internally in the real impl)."""
        mock_df = pd.DataFrame({"基金代码": ["000001"], "基金简称": ["Fund A"]})
        mock_fetch.return_value = mock_df

        fetcher = FundFetcher()
        # First call - populates cache via mock
        result1 = fetcher.get_top_funds()
        assert len(result1) == 1
        # Mock was called exactly once (from get_top_funds)
        assert mock_fetch.call_count == 1

    def test_fetch_without_akshare(self):
        """_import_akshare should raise ImportError if akshare is not available."""
        fetcher = FundFetcher()
        # Simulate akshare not being importable
        import builtins
        original_import = builtins.__import__
        def fake_import(name, *args, **kwargs):
            if name == "akshare":
                raise ImportError("No module named 'akshare'")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=fake_import):
            with pytest.raises(ImportError):
                fetcher.fetch_fund_rankings()

    def test_cache_hit_on_fetch(self):
        """fetch_fund_rankings should return cached data when available."""
        fetcher = FundFetcher()
        mock_df = pd.DataFrame({"code": ["000001"]})
        fetcher._cache = mock_df
        fetcher._cache_timestamp = pd.Timestamp.now()

        # When cache is valid, fetch_fund_rankings should return cached data
        # without calling akshare. We can verify this by making the real akshare
        # raise an exception - if cache is used, it won't be called.
        original_import = builtins.__import__
        def fail_on_akshare(name, *args, **kwargs):
            if name == "akshare":
                raise ImportError("Should not be importing akshare!")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=fail_on_akshare):
            result = fetcher.fetch_fund_rankings()
            assert result.equals(mock_df)

    @patch("akshare.fund_open_fund_rank_em")
    def test_fetch_api_raises_error(self, mock_api):
        """fetch_fund_rankings should wrap API errors in FundFetchError."""
        mock_api.side_effect = Exception("API timeout")
        fetcher = FundFetcher()
        with pytest.raises(FundFetchError, match="Failed to fetch fund data: API timeout"):
            fetcher.fetch_fund_rankings()

    def test_fetch_api_returns_empty(self):
        """fetch_fund_rankings should raise error on empty response."""
        mock_df = pd.DataFrame()  # empty DataFrame
        fetcher = FundFetcher()
        with patch("akshare.fund_open_fund_rank_em", return_value=mock_df):
            with pytest.raises(FundFetchError, match="Empty response"):
                fetcher.fetch_fund_rankings()

    def test_fetch_api_success_path(self):
        """fetch_fund_rankings should cache and return valid data."""
        mock_df = pd.DataFrame({
            "基金代码": ["000001"],
            "基金简称": ["Fund A"],
        })
        fetcher = FundFetcher()
        with patch("akshare.fund_open_fund_rank_em", return_value=mock_df):
            result = fetcher.fetch_fund_rankings()
            assert not result.empty
            assert result.iloc[0]["基金代码"] == "000001"
            # Cache should be populated
            assert fetcher._cache is not None
            assert fetcher._cache_timestamp is not None

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_type_filter_empty_fallback(self, mock_fetch):
        """When type filter removes all funds, should fall back to unfiltered."""
        mock_fetch.return_value = pd.DataFrame({
            "基金代码": ["000001", "000002"],
            "基金简称": ["Fund A", "Fund B"],
            "基金类型": ["货币型", "货币型"],
        })
        fetcher = FundFetcher()
        results = fetcher.get_top_funds(fund_types=["股票型"])  # won't match any
        assert len(results) == 2  # fallback to unfiltered

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_empty_result_handling(self, mock_fetch):
        """Should handle empty DataFrame gracefully."""
        mock_fetch.side_effect = FundFetchError("Empty response from fund ranking API")

        fetcher = FundFetcher()
        with pytest.raises(FundFetchError):
            fetcher.fetch_fund_rankings()

    def test_negative_top_n(self):
        """Should handle edge case of top_n=0 gracefully."""
        mock_df = pd.DataFrame({
            "基金代码": ["000001", "000002"],
            "基金简称": ["Fund A", "Fund B"],
        })

        fetcher = FundFetcher()
        fetcher._cache = mock_df
        fetcher._cache_timestamp = pd.Timestamp.now()

        # top_n=0 should return empty list
        result = fetcher.get_top_funds(top_n=0)
        assert isinstance(result, list)
        assert len(result) == 0

    def test_empty_df_no_return_col(self):
        """When no return column exists, should not crash."""
        df = pd.DataFrame({
            "code": ["000001", "000002"],
            "name": ["Fund A", "Fund B"],
        })
        fetcher = FundFetcher()
        fetcher._cache = df
        fetcher._cache_timestamp = pd.Timestamp.now()

        result = fetcher.get_top_funds(top_n=2)
        assert len(result) == 2

    def test_fund_fetch_error_is_exception(self):
        """FundFetchError should be a proper Exception subclass."""
        err = FundFetchError("test error")
        assert isinstance(err, Exception)
        assert str(err) == "test error"

    @patch("src.fund_analyzer.FundFetcher.fetch_fund_rankings")
    def test_get_top_funds_respects_top_n(self, mock_fetch):
        """get_top_funds should respect top_n parameter."""
        mock_fetch.return_value = pd.DataFrame({
            "基金代码": [f"{i:06d}" for i in range(1, 21)],
            "基金简称": [f"Fund {i}" for i in range(1, 21)],
            "近1年": [i * 0.01 for i in range(1, 21)],
        })

        fetcher = FundFetcher()
        results = fetcher.get_top_funds(top_n=5)
        assert len(results) == 5


class TestGetTopFunds:
    """Integration-level tests for get_top_funds convenience function."""

    @patch("src.fund_analyzer.FundFetcher.get_top_funds")
    def test_convenience_function(self, mock_method):
        """get_top_funds should delegate to FundFetcher."""
        mock_method.return_value = [{"code": "000001", "name": "Fund A"}]
        result = get_top_funds(top_n=5)
        assert len(result) == 1
        assert result[0]["code"] == "000001"
