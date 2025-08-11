"""Main entry point for MaffFx trading signals bot."""

import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

from config.settings import settings
from database.database import init_database
from bot.telegram_bot import bot_instance
from bot.scheduler import scheduler_instance

# Create logs directory
Path("logs").mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.log_file),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main application entry point."""
    try:
        logger.info("Starting MaffFx trading signals bot...")
        
        # Initialize database
        logger.info("Initializing database...")
        init_database()
        
        # Initialize bot
        logger.info("Initializing Telegram bot...")
        await bot_instance.initialize()
        
        # Start scheduler
        logger.info("Starting signal scheduler...")
        await scheduler_instance.start()
        
        # Start bot
        logger.info("Starting bot...")
        await bot_instance.run()
        
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    except Exception as e:
        logger.error(f"Critical error: {e}")
        raise
    finally:
        logger.info("Shutting down...")
        
        # Stop scheduler
        if scheduler_instance.is_running:
            await scheduler_instance.stop()
        
        # Stop bot
        if bot_instance.is_running:
            await bot_instance.stop()
        
        logger.info("Shutdown complete")


if __name__ == "__main__":
    """Run the application."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application terminated by user")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        sys.exit(1)
