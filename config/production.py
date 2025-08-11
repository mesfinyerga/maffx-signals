"""Production configuration for Render deployment."""

import os
from config.settings import Settings

class ProductionSettings(Settings):
    """Production-specific settings for Render deployment."""
    
    def __init__(self):
        super().__init__()
        
        # Override database URL for production PostgreSQL
        if os.getenv('DATABASE_URL'):
            self.database_url = os.getenv('DATABASE_URL')
            
        # Ensure we're using production Redis if available
        if os.getenv('REDIS_URL'):
            self.redis_url = os.getenv('REDIS_URL')
        else:
            # Fallback to in-memory for free tier
            self.redis_url = None
            
        # Production logging
        self.log_level = "INFO"
        self.log_file = "/tmp/maffx.log"  # Render temp directory

# Use production settings in production
production_settings = ProductionSettings()
