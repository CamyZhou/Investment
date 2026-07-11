"""Tests for China Fund Top10."""

import sys
from pathlib import Path

# Ensure src is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.config import config, AppConfig


class TestConfig:
    """Test configuration module."""

    def test_config_defaults(self):
        """Config should have sensible defaults."""
        assert config.top_n == 10
        assert config.title == "China Fund Top10"
        assert config.version == "1.0.0"

    def test_config_fund_types(self):
        """Should include major fund categories."""
        types = config.fund_types
        assert "股票型" in types
        assert "混合型" in types
        assert "指数型" in types

    def test_config_custom_values(self):
        """Custom config should override defaults."""
        custom = AppConfig(top_n=5, title="Custom")
        assert custom.top_n == 5
        assert custom.title == "Custom"
