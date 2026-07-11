"""Core fund analysis logic.

Fetches Chinese fund data and computes top performers over 1 year.
Uses AKShare (https://akshare.akfamily.xyz) as data source.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd

from src.config import config

logger = logging.getLogger(__name__)


class FundFetchError(Exception):
    """Custom exception for fund fetch failures."""
    pass


class FundFetcher:
    """Handles fetching fund data from AKShare."""

    def __init__(self) -> None:
        self._cache: Optional[pd.DataFrame] = None
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl = timedelta(hours=1)

    def fetch_fund_rankings(self, force_refresh: bool = False) -> pd.DataFrame:
        """Fetch fund ranking data from EastMoney via AKShare.

        Returns a DataFrame with columns including fund code, name,
        and various performance metrics.

        Raises:
            ImportError: If akshare is not installed.
            FundFetchError: If the API call fails.
        """
        if not force_refresh and self._cache is not None:
            if self._cache_timestamp and datetime.now() - self._cache_timestamp < self._cache_ttl:
                logger.info("Returning cached fund data")
                return self._cache

        try:
            import akshare as ak
        except ImportError:
            raise ImportError(
                "akshare is required. Install with: pip install akshare"
            )

        try:
            # Fetch open-end fund rankings from EastMoney
            # This returns a comprehensive DataFrame
            logger.info("Fetching fund rankings from AKShare/EastMoney...")
            raw = ak.fund_open_fund_rank_em()

            if raw is None or raw.empty:
                raise ValueError("Empty response from fund ranking API")

            self._cache = raw
            self._cache_timestamp = datetime.now()
            return raw

        except Exception as e:
            raise FundFetchError(f"Failed to fetch fund data: {e}")

    def get_top_funds(
        self,
        top_n: Optional[int] = None,
        fund_types: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get top N best-performing funds.

        Args:
            top_n: Number of funds to return (defaults to config.top_n).
            fund_types: Fund categories to include (defaults to config.fund_types).

        Returns:
            List of fund dicts with keys: code, name, type, return_1y, nav, etc.
        """
        top_n = top_n if top_n is not None else config.top_n
        fund_types = fund_types or config.fund_types

        df = self.fetch_fund_rankings()

        # Normalize column names (AKShare columns may vary by version)
        df_clean = self._normalize_columns(df)

        # Filter by fund type if column exists
        if "fund_type" in df_clean.columns and fund_types:
            mask = df_clean["fund_type"].str.contains(
                "|".join(fund_types), na=False
            )
            df_filtered = df_clean[mask].copy()
        else:
            df_filtered = df_clean.copy()

        if df_filtered.empty:
            logger.warning("No funds found after type filter; returning unfiltered")
            df_filtered = df_clean.copy()

        # Look for 1-year return column (may be named differently)
        return_col = self._find_return_column(df_filtered)

        if return_col:
            # Sort by 1-year return descending
            df_filtered = df_filtered.sort_values(return_col, ascending=False)
        else:
            logger.warning("No return column found; returning raw top N")
            return df_filtered.head(top_n).to_dict("records")

        # Select and rename columns for output
        results = df_filtered.head(top_n).to_dict("records")

        return results

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize AKShare column names to a standard set."""
        column_map = {
            "基金代码": "code",
            "基金简称": "name",
            "基金类型": "fund_type",
            "最新净值": "nav",
            "累计净值": "cumulative_nav",
            "日涨幅": "daily_change",
            "近1周": "return_1w",
            "近1月": "return_1m",
            "近3月": "return_3m",
            "近6月": "return_6m",
            "近1年": "return_1y",
            "近2年": "return_2y",
            "近3年": "return_3y",
            "今年来": "return_ytd",
            "成立来": "return_since_inception",
        }
        return df.rename(columns=column_map)

    def _find_return_column(self, df: pd.DataFrame) -> Optional[str]:
        """Find the 1-year return column in the DataFrame."""
        candidates = ["return_1y", "近1年", "1年收益", "年化回报"]
        for col in candidates:
            if col in df.columns:
                return col
        # Fallback: try any column containing '1年'
        for col in df.columns:
            if "1年" in str(col) or "year" in str(col).lower():
                return col
        return None

    def invalidate_cache(self) -> None:
        """Force next fetch to hit the API."""
        self._cache = None
        self._cache_timestamp = None


# Convenience functions
def get_top_funds(top_n: int = 10) -> List[Dict[str, Any]]:
    """Convenience wrapper to get top N funds."""
    fetcher = FundFetcher()
    return fetcher.get_top_funds(top_n=top_n)
