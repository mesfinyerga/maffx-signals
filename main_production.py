"""Production entry point for MaffFx trading signals bot (Render deployment)."""

import asyncio
import logging
import sys
import os
from pathlib import Path

# Set production environment
os.environ['ENV'] = 'production'

from config.settings import settings
from database.database import init_database
from bot.telegram_bot import bot_instance

# Production logging setup
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)  # Render logs to stdout
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main application entry point for production."""
    try:
        logger.info("🚀 Starting MaffFx trading signals bot (PRODUCTION)...")
        
        # Initialize database
        logger.info("📦 Initializing database...")
        init_database()
        
        # Initialize bot
        logger.info("🤖 Initializing Telegram bot...")
        await bot_instance.initialize()
        
        # Note: Skip scheduler in basic free deployment to avoid resource limits
        logger.info("⚠️ Running in lightweight mode (no scheduler)")
        
        # Start bot
        logger.info("🚀 Starting bot...")
        await bot_instance.run()
        
    except KeyboardInterrupt:
        logger.info("👋 Received interrupt signal")
    except Exception as e:
        logger.error(f"❌ Critical error: {e}")
        raise
    finally:
        logger.info("🔄 Shutting down...")
        
        # Stop bot
        if bot_instance.is_running:
            await bot_instance.stop()
        
        logger.info("✅ Shutdown complete")


if __name__ == "__main__":
    """Run the production application."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Application terminated by user")
    except Exception as e:
        logger.error(f"💥 Failed to start application: {e}")
        sys.exit(1)
