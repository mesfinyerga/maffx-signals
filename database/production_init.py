"""Production database initialization for PostgreSQL."""

import os
import logging
from sqlalchemy import create_engine, text
from database.models import Base
from config.settings import settings

logger = logging.getLogger(__name__)

def init_production_database():
    """Initialize database for production (PostgreSQL on Render)."""
    try:
        logger.info("🗄️ Initializing production database...")
        
        # Get database URL (Render provides this automatically)
        db_url = os.getenv('DATABASE_URL') or settings.database_url
        
        # Handle PostgreSQL URL format differences
        if db_url.startswith('postgres://'):
            db_url = db_url.replace('postgres://', 'postgresql://', 1)
        
        logger.info(f"📊 Connecting to database: {db_url[:30]}...")
        
        # Create engine
        engine = create_engine(db_url, echo=False)
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            logger.info("✅ Database connection successful")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created/verified")
        
        return engine
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise

if __name__ == "__main__":
    init_production_database()
