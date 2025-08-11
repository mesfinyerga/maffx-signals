"""Configuration settings for MaffFx trading signals bot."""

import os
from typing import List, Optional
from dotenv import load_dotenv
from pydantic import BaseModel, validator
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Telegram Configuration
    telegram_bot_token: str
    telegram_channel_id: str
    telegram_admin_group_id: Optional[str] = None
    telegram_premium_group_id: Optional[str] = None
    
    # Database Configuration
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    
    # Trading API Configuration
    oanda_api_key: Optional[str] = None
    oanda_account_id: Optional[str] = None
    oanda_environment: str = "practice"
    alpha_vantage_api_key: Optional[str] = None
    
    # Payment Configuration
    stripe_secret_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    paypal_client_id: Optional[str] = None
    paypal_client_secret: Optional[str] = None
    paypal_environment: str = "sandbox"
    
    # Subscription Plans
    monthly_plan_price: float = 29.99
    quarterly_plan_price: float = 79.99
    annual_plan_price: float = 299.99
    free_trial_days: int = 7
    
    # Signal Configuration
    signals_per_day: int = 3
    confidence_threshold: float = 0.75
    min_risk_reward_ratio: float = 1.5
    max_risk_reward_ratio: float = 4.0
    
    # Timing Configuration (UTC times)
    london_session_start: str = "07:00"
    london_session_end: str = "16:00"
    ny_session_start: str = "12:00"
    ny_session_end: str = "21:00"
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/maffx.log"
    
    # Security
    secret_key: str
    jwt_secret: str
    
    # Currency pairs to analyze
    currency_pairs: List[str] = [
        "EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", 
        "USD/CAD", "USD/CHF", "NZD/USD", "EUR/GBP",
        "EUR/JPY", "GBP/JPY"
    ]
    
    # Timeframes for analysis
    timeframes: List[str] = ["1H", "4H", "1D"]
    
    @validator('database_url')
    def validate_database_url(cls, v):
        if not v or not v.startswith(('postgresql://', 'sqlite://')):
            raise ValueError('DATABASE_URL must be a valid PostgreSQL or SQLite URL')
        return v
    
    @validator('telegram_bot_token')
    def validate_telegram_token(cls, v):
        if not v or len(v) < 40:
            raise ValueError('TELEGRAM_BOT_TOKEN must be a valid bot token')
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
