"""Configuration for China Fund Top10 application."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class AppConfig:
    """Application configuration."""

    # Fund categories to scan
    fund_types: List[str] = field(
        default_factory=lambda: [
            "股票型",      # Equity funds
            "混合型",      # Hybrid funds
            "指数型",      # Index funds
        ]
    )

    # Top N results to return
    top_n: int = 10

    # Sort column - sort by 1-week return
    sort_column: str = "近1周"

    # Period display columns in order
    period_columns: List[str] = field(
        default_factory=lambda: [
            "近1周",
            "近1月",
            "近3月",
            "近6月",
            "近1年",
        ]
    )

    # App metadata
    title: str = "China Fund Top10 Weekly"
    description: str = "Top 10 best-performing Chinese funds over the past week"
    version: str = "2.0.0"


# Global singleton
config = AppConfig()
