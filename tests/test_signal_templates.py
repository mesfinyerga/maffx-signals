"""Tests for signal templates module."""

import pytest
from datetime import datetime, timezone
from templates.signal_templates import SignalFormatter
from database.models import Signal, ConfidenceLevel, SignalStatus


@pytest.fixture
def signal_formatter():
    """Create signal formatter instance."""
    return SignalFormatter()


@pytest.fixture
def sample_signal():
    """Create sample signal for testing."""
    return Signal(
        signal_id="EURUSD_20241201_080000",
        currency_pair="EUR/USD",
        timeframe="1H",
        entry_point=1.08450,
        stop_loss=1.08200,
        take_profit=1.08950,
        direction="BUY",
        risk_reward_ratio=2.0,
        confidence_level=ConfidenceLevel.HIGH,
        rationale="Bullish momentum identified. RSI indicates oversold recovery.",
        indicators={"RSI": "42.50", "MACD": "0.00234"},
        market_session="london",
        status=SignalStatus.PENDING
    )


def test_format_signal(signal_formatter, sample_signal):
    """Test signal formatting."""
    formatted = signal_formatter.format_signal(sample_signal)
    
    assert "MAFFX FOREX SIGNAL" in formatted
    assert "BUY EUR/USD" in formatted
    assert "1.08450" in formatted
    assert "1.08200" in formatted
    assert "1.08950" in formatted
    assert "HIGH" in formatted
    assert "1:2.0" in formatted


def test_format_signal_update(signal_formatter, sample_signal):
    """Test signal update formatting."""
    sample_signal.status = SignalStatus.HIT_TP
    sample_signal.actual_exit = 1.08950
    sample_signal.pips_gained = 50.0
    
    formatted = signal_formatter.format_signal_update(sample_signal, "4.2h")
    
    assert "TARGET HIT" in formatted
    assert "1.08950" in formatted
    assert "50.0" in formatted


def test_format_disclaimer(signal_formatter):
    """Test disclaimer formatting."""
    disclaimer = signal_formatter.format_disclaimer()
    
    assert "IMPORTANT DISCLAIMER" in disclaimer
    assert "Risk Warning" in disclaimer
    assert "substantial risk" in disclaimer


def test_format_subscription_reminder(signal_formatter):
    """Test subscription reminder formatting."""
    reminder = signal_formatter.format_subscription_reminder("John", 3)
    
    assert "SUBSCRIPTION REMINDER" in reminder
    assert "John" in reminder
    assert "3 days" in reminder


def test_format_daily_summary(signal_formatter):
    """Test daily summary formatting."""
    signals = []  # Empty list for testing
    stats = {
        'date': 'December 1, 2024',
        'total_signals': 3,
        'successful': 2,
        'failed': 1,
        'pending': 0,
        'win_rate': '67',
        'total_pips': '+75.0',
        'avg_ratio': '2.1',
        'best_pair': 'EUR/USD',
        'best_pips': '50.0',
        'weekly_win_rate': '72',
        'weekly_pips': '+245.0'
    }
    
    summary = signal_formatter.format_daily_summary(signals, stats)
    
    assert "MAFFX DAILY SUMMARY" in summary
    assert "December 1, 2024" in summary
    assert "3" in summary
    assert "67%" in summary


if __name__ == "__main__":
    pytest.main([__file__])
