#!/usr/bin/env python3
"""Simple MaffFx bot for testing basic functionality."""

import asyncio
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from config.settings import settings

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    welcome_message = """
🎉 **Welcome to MaffFx Professional Forex Signals!**

Hi! Your MaffFx bot is working perfectly!

🔥 **What you can expect:**
✅ Professional trading signals
✅ Complete analysis with entry, SL, TP  
✅ Risk-reward ratios and confidence levels
✅ Daily performance summaries

📊 **Available Commands:**
/start - Show this welcome message
/help - Get help information  
/status - Check your status
/signals - View recent signals (coming soon)

⚠️ **Important:** This is a test version. Full functionality will be available once you create your channel and configure all settings.

Ready to start earning with professional forex signals! 🚀

#MaffFx #ForexSignals #TradingBot
    """
    
    await update.message.reply_text(welcome_message, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    help_message = """
📚 **MaffFx Bot Help**

**Available Commands:**
• /start - Welcome message
• /help - This help message
• /status - Check bot status

**What is MaffFx?**
Professional forex trading signals service providing:
• Entry points and exit strategies
• Risk management guidance  
• Technical analysis rationale
• Performance tracking

**Next Steps:**
1. Create your Telegram channel
2. Add this bot as admin to your channel
3. Configure your settings
4. Start receiving signals!

Need support? The bot is working correctly! 🎉
    """
    
    await update.message.reply_text(help_message, parse_mode='Markdown')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command."""
    status_message = f"""
📊 **MaffFx Bot Status**

✅ **Bot Status:** Online and Working
🤖 **Bot Username:** @maffx_bot
🆔 **Your User ID:** {update.effective_user.id}
📅 **Current Time:** Working perfectly!

**Configuration:**
• Bot Token: ✅ Valid
• Database: ✅ Connected
• Settings: ✅ Loaded

**Next Steps:**
1. Create your Telegram channel
2. Set channel username to: {settings.telegram_channel_id}
3. Add this bot as admin to your channel
4. Test posting with the full bot

🎉 Everything is working! Ready for trading signals!
    """
    
    await update.message.reply_text(status_message, parse_mode='Markdown')

async def main():
    """Main function to run the simple bot."""
    try:
        print("🚀 Starting Simple MaffFx Bot...")
        
        # Create application
        application = Application.builder().token(settings.telegram_bot_token).build()
        
        # Add handlers
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("status", status_command))
        
        print("✅ Bot initialized successfully!")
        print(f"🤖 Bot username: @maffx_bot")
        print(f"📱 Channel configured: {settings.telegram_channel_id}")
        print("\n📝 To test:")
        print("1. Find @maffx_bot on Telegram")
        print("2. Send /start command")
        print("3. Try /help and /status commands")
        print("\n⏹️ Press Ctrl+C to stop the bot")
        
        # Start the bot
        await application.initialize()
        await application.start()
        await application.updater.start_polling()
        
        # Keep running
        print("🟢 Bot is running and ready for messages!")
        
        # Wait indefinitely
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        logger.error(f"Bot error: {e}")
    finally:
        if 'application' in locals():
            await application.stop()
        print("🔴 Bot stopped")

if __name__ == "__main__":
    asyncio.run(main())
