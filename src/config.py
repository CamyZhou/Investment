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
    
    # AKShare fund API endpoint name
    fund_performance_api: str = "fund_etf_hist_em"
    
    # App metadata
    title: str = "China Fund Top10"
    description: str = "Top 10 best-performing Chinese funds over the past year"
    version: str = "1.0.0"


# Global singleton
config = AppConfig()
