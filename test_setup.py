#!/usr/bin/env python3
"""Quick setup test for MaffFx bot."""

import sys
import os
from pathlib import Path

def test_imports():
    """Test if all modules can be imported."""
    try:
        print("🧪 Testing imports...")
        
        from config.settings import settings
        print("✅ Settings loaded")
        
        from database.database import get_db_session
        print("✅ Database connection available")
        
        from database.models import User, Signal
        print("✅ Database models loaded")
        
        from templates.signal_templates import signal_formatter
        print("✅ Signal templates loaded")
        
        from analysis.market_analyzer import MarketAnalyzer
        print("✅ Market analyzer loaded")
        
        print("✅ All imports successful!")
        return True
        
    except Exception as e:
        print(f"❌ Import error: {e}")
        return False

def test_database():
    """Test database connectivity."""
    try:
        print("\n🗄️ Testing database...")
        
        from database.database import get_db_session
        from database.models import User
        
        db = get_db_session()
        
        # Try to query (will create tables if needed)
        users = db.query(User).count()
        print(f"✅ Database query successful: {users} users found")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def test_configuration():
    """Test configuration."""
    try:
        print("\n⚙️ Testing configuration...")
        
        from config.settings import settings
        
        # Check required settings
        if not settings.telegram_bot_token:
            print("❌ TELEGRAM_BOT_TOKEN not configured")
            return False
        print("✅ Telegram bot token configured")
        
        if not settings.secret_key:
            print("❌ SECRET_KEY not configured")
            return False
        print("✅ Secret key configured")
        
        print(f"✅ Database URL: {settings.database_url}")
        print(f"✅ Channel ID: {settings.telegram_channel_id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

def test_signal_generation():
    """Test signal template generation."""
    try:
        print("\n📊 Testing signal generation...")
        
        from templates.signal_templates import signal_formatter
        from database.models import Signal, ConfidenceLevel, SignalStatus
        from datetime import datetime, timezone
        
        # Create test signal
        test_signal = Signal(
            signal_id="TEST_20241201_120000",
            currency_pair="EUR/USD",
            timeframe="1H",
            entry_point=1.08450,
            stop_loss=1.08200,
            take_profit=1.08950,
            direction="BUY",
            risk_reward_ratio=2.0,
            confidence_level=ConfidenceLevel.HIGH,
            rationale="Test signal for setup verification",
            market_session="london",
            status=SignalStatus.PENDING
        )
        
        # Format signal
        formatted = signal_formatter.format_signal(test_signal)
        
        if "MAFFX FOREX SIGNAL" in formatted:
            print("✅ Signal formatting works")
            print("\n📝 Sample signal preview:")
            print("=" * 50)
            print(formatted[:200] + "...")
            print("=" * 50)
            return True
        else:
            print("❌ Signal formatting failed")
            return False
            
    except Exception as e:
        print(f"❌ Signal generation error: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 MaffFx Setup Test")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_configuration,
        test_database,
        test_signal_generation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        else:
            print(f"\n❌ Test failed: {test.__name__}")
    
    print(f"\n📋 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Your MaffFx bot is ready!")
        print("\n📝 Next steps:")
        print("1. Add your trading API keys to .env (OANDA_API_KEY, etc.)")
        print("2. Create your Telegram channel and add the bot")
        print("3. Run: python main.py")
        print("4. Test with /start command in your bot")
        return True
    else:
        print(f"\n❌ {total - passed} tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
