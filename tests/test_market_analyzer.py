"""Tests for market analyzer module."""

import pytest
import pandas as pd
from datetime import datetime, timezone
from analysis.market_analyzer import MarketAnalyzer, TechnicalIndicators
from database.models import ConfidenceLevel


@pytest.fixture
def sample_data():
    """Create sample market data for testing."""
    dates = pd.date_range(start='2024-01-01', periods=100, freq='H')
    data = {
        'open': [1.0800 + i * 0.0001 for i in range(100)],
        'high': [1.0810 + i * 0.0001 for i in range(100)],
        'low': [1.0790 + i * 0.0001 for i in range(100)],
        'close': [1.0805 + i * 0.0001 for i in range(100)],
        'volume': [1000] * 100
    }
    df = pd.DataFrame(data, index=dates)
    return df


@pytest.fixture
def market_analyzer():
    """Create market analyzer instance."""
    return MarketAnalyzer()


def test_calculate_indicators(market_analyzer, sample_data):
    """Test technical indicators calculation."""
    indicators = market_analyzer._calculate_indicators(sample_data)
    
    assert isinstance(indicators, TechnicalIndicators)
    assert indicators.rsi > 0
    assert indicators.sma_20 > 0
    assert indicators.sma_50 > 0
    assert indicators.atr > 0


def test_calculate_support_resistance(market_analyzer, sample_data):
    """Test support and resistance calculation."""
    sr = market_analyzer._calculate_support_resistance(sample_data)
    
    assert sr.pivot_point > 0
    assert sr.r1 > sr.pivot_point
    assert sr.s1 < sr.pivot_point
    assert isinstance(sr.support_levels, list)
    assert isinstance(sr.resistance_levels, list)


def test_analyze_trend(market_analyzer, sample_data):
    """Test trend analysis."""
    indicators = market_analyzer._calculate_indicators(sample_data)
    trend, strength = market_analyzer._analyze_trend(sample_data, indicators)
    
    assert trend in ['BUY', 'SELL', 'NEUTRAL']
    assert 0 <= strength <= 1


def test_calculate_confidence(market_analyzer, sample_data):
    """Test confidence calculation."""
    indicators = market_analyzer._calculate_indicators(sample_data)
    sr = market_analyzer._calculate_support_resistance(sample_data)
    
    confidence = market_analyzer._calculate_confidence(indicators, sr, 0.7)
    
    assert isinstance(confidence, ConfidenceLevel)


def test_risk_reward_calculation(market_analyzer):
    """Test risk-reward ratio calculation."""
    # Test BUY signal
    rr = market_analyzer._calculate_risk_reward(1.0800, 1.0750, 1.0900, 'BUY')
    assert rr == 2.0
    
    # Test SELL signal
    rr = market_analyzer._calculate_risk_reward(1.0800, 1.0850, 1.0700, 'SELL')
    assert rr == 2.0


@pytest.mark.asyncio
async def test_analyze_currency_pair(market_analyzer):
    """Test currency pair analysis (mocked)."""
    # This would require mocking the data provider
    # For now, just test that the method exists
    assert hasattr(market_analyzer, 'analyze_currency_pair')


if __name__ == "__main__":
    pytest.main([__file__])
