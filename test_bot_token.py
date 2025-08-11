#!/usr/bin/env python3
"""Test Telegram bot token connectivity."""

import asyncio
import sys
from config.settings import settings

async def test_bot_token():
    """Test if the bot token works."""
    try:
        print("🧪 Testing Telegram bot token...")
        print(f"Token starts with: {settings.telegram_bot_token[:10]}...")
        
        # Import and test telegram bot
        from telegram import Bot
        
        bot = Bot(token=settings.telegram_bot_token)
        
        # Get bot information
        bot_info = await bot.get_me()
        
        print(f"✅ Bot connected successfully!")
        print(f"🤖 Bot name: {bot_info.first_name}")
        print(f"📱 Bot username: @{bot_info.username}")
        print(f"🆔 Bot ID: {bot_info.id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot token test failed: {e}")
        print("\n💡 Possible issues:")
        print("1. Invalid bot token")
        print("2. Network connection problem")
        print("3. Bot token format error")
        print("\n🔧 To fix:")
        print("1. Get a new token from @BotFather on Telegram")
        print("2. Update TELEGRAM_BOT_TOKEN in .env file")
        print("3. Make sure you have internet connection")
        return False

async def main():
    """Main test function."""
    print("🚀 MaffFx Bot Token Test")
    print("=" * 30)
    
    success = await test_bot_token()
    
    if success:
        print("\n🎉 Your bot token is working!")
        print("You can now start the main bot with: python main.py")
    else:
        print("\n❌ Please fix the bot token first")
    
    return success

if __name__ == "__main__":
    try:
        result = asyncio.run(main())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n👋 Test cancelled")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
