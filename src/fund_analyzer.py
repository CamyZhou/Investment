"""
Fund Analyzer
=============
Fetches Chinese fund data from EastMoney via AKShare.
Company info and trends are separate lazy-loaded endpoints.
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
        """Fetch fund ranking data from EastMoney via AKShare."""
        if not force_refresh and self._cache is not None:
            if self._cache_timestamp and datetime.now() - self._cache_timestamp < self._cache_ttl:
                logger.info("Returning cached fund data")
                return self._cache

        try:
            import akshare as ak
        except ImportError:
            raise ImportError("akshare is required")

        try:
            logger.info("Fetching fund rankings...")
            raw = ak.fund_open_fund_rank_em()
            if raw is None or raw.empty:
                raise ValueError("Empty response")
            raw = raw.loc[:, ~raw.columns.str.match(r'^_$')]
            self._cache = raw
            self._cache_timestamp = datetime.now()
            return raw
        except Exception as e:
            raise FundFetchError(f"Failed to fetch fund data: {e}")

    def get_top_funds(
        self,
        top_n: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Get top N funds sorted by 1-week return.

        Returns basic fund info. Company/trend loaded separately.
        """
        top_n = top_n if top_n is not None else config.top_n
        sort_col = config.sort_column

        df = self.fetch_fund_rankings()

        # Normalize columns
        column_map = {
            "基金代码": "code",
            "基金简称": "name",
            "日期": "date",
            "单位净值": "nav",
            "累计净值": "cumulative_nav",
            "日增长率": "daily_change",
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
        for ch, en in column_map.items():
            if ch in df.columns:
                df[en] = df[ch]

        # Ensure numeric columns
        for col in config.period_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # Sort by 1-week return descending
        if sort_col in df.columns:
            df = df.sort_values(sort_col, ascending=False, na_position="last")
        else:
            logger.warning(f"Sort column '{sort_col}' not found")
            return df.head(top_n).to_dict("records")

        top_df = df.head(top_n).copy()

        # Convert to dicts, serializing dates and NaN
        results = []
        for _, row in top_df.iterrows():
            d = row.to_dict()
            for k, v in list(d.items()):
                if hasattr(v, "isoformat"):
                    d[k] = v.isoformat()[:10]
                elif isinstance(v, float) and pd.isna(v):
                    d[k] = None
            results.append(d)

        return results

    def get_fund_trend(self, code: str) -> List[Dict]:
        """Get NAV history for one fund (lazy-loaded)."""
        try:
            import akshare as ak
            df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
            if df is None or df.empty:
                return []
            df = df.tail(250)
            date_col = df.columns[0]
            nav_col = df.columns[1]
            trend = []
            for _, row in df.iterrows():
                trend.append({
                    "date": str(row[date_col])[:10],
                    "nav": float(row[nav_col]) if pd.notna(row[nav_col]) else None,
                })
            step = max(1, len(trend) // 60)
            return trend[::step]
        except Exception as e:
            logger.debug(f"Trend fetch failed for {code}: {e}")
            return []

    def get_fund_company(self, code: str) -> str:
        """Get fund management company (lazy-loaded)."""
        try:
            import akshare as ak
            df = ak.fund_manager_em()
            code_str = str(code).strip()
            match = df[df["基金代码"].astype(str).str.strip() == code_str]
            if not match.empty:
                return str(match.iloc[0].get("基金管理人", "N/A"))
        except Exception as e:
            logger.debug(f"Company fetch failed for {code}: {e}")
        return "N/A"

    def invalidate_cache(self) -> None:
        self._cache = None
        self._cache_timestamp = None


def get_top_funds(top_n: int = 10) -> List[Dict[str, Any]]:
    """Convenience wrapper."""
    return FundFetcher().get_top_funds(top_n=top_n)
