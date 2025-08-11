"""Database models for MaffFx trading signals platform."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, 
    Text, ForeignKey, Enum, JSON, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


class SubscriptionStatus(enum.Enum):
    """Subscription status enumeration."""
    TRIAL = "trial"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class SignalStatus(enum.Enum):
    """Signal status enumeration."""
    PENDING = "pending"
    POSTED = "posted"
    HIT_TP = "hit_tp"
    HIT_SL = "hit_sl"
    EXPIRED = "expired"


class ConfidenceLevel(enum.Enum):
    """Signal confidence level enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class User(Base):
    """User model for subscribers."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, index=True)
    first_name = Column(String)
    last_name = Column(String)
    email = Column(String, index=True)
    phone = Column(String)
    
    # Subscription details
    subscription_status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.TRIAL)
    subscription_start = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    subscription_end = Column(DateTime)
    trial_used = Column(Boolean, default=False)
    
    # Payment details
    stripe_customer_id = Column(String)
    paypal_customer_id = Column(String)
    
    # Preferences
    preferred_currency_pairs = Column(JSON)
    notifications_enabled = Column(Boolean, default=True)
    timezone = Column(String, default="UTC")
    
    # Tracking
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    last_seen = Column(DateTime)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    subscriptions = relationship("Subscription", back_populates="user")
    signal_interactions = relationship("SignalInteraction", back_populates="user")


class Subscription(Base):
    """Subscription model for tracking payments."""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Subscription details
    plan_type = Column(String, nullable=False)  # monthly, quarterly, annual
    amount = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    
    # Payment details
    payment_method = Column(String)  # stripe, paypal
    payment_id = Column(String)
    transaction_id = Column(String)
    
    # Status and timing
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    
    # Tracking
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    user = relationship("User", back_populates="subscriptions")


class Signal(Base):
    """Trading signal model."""
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Signal identification
    signal_id = Column(String, unique=True, index=True, nullable=False)
    currency_pair = Column(String, nullable=False, index=True)
    timeframe = Column(String, nullable=False)
    
    # Trading details
    entry_point = Column(Float, nullable=False)
    stop_loss = Column(Float, nullable=False)
    take_profit = Column(Float, nullable=False)
    direction = Column(String, nullable=False)  # BUY or SELL
    
    # Analysis
    risk_reward_ratio = Column(Float, nullable=False)
    confidence_level = Column(Enum(ConfidenceLevel), nullable=False)
    rationale = Column(Text)
    
    # Market analysis data
    indicators = Column(JSON)  # RSI, MACD, MA values, etc.
    support_resistance = Column(JSON)
    market_session = Column(String)  # london, ny, asian
    
    # Status and timing
    status = Column(Enum(SignalStatus), default=SignalStatus.PENDING)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    posted_at = Column(DateTime)
    expires_at = Column(DateTime)
    closed_at = Column(DateTime)
    
    # Results
    actual_entry = Column(Float)
    actual_exit = Column(Float)
    pips_gained = Column(Float)
    success = Column(Boolean)
    
    # Telegram message details
    telegram_message_id = Column(String)
    channel_message_id = Column(String)
    
    # Relationships
    interactions = relationship("SignalInteraction", back_populates="signal")
    
    # Indexes
    __table_args__ = (
        Index('idx_signal_pair_time', currency_pair, created_at),
        Index('idx_signal_status_time', status, created_at),
    )


class SignalInteraction(Base):
    """User interactions with signals (views, follows, etc.)."""
    __tablename__ = "signal_interactions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    signal_id = Column(Integer, ForeignKey("signals.id"), nullable=False)
    
    # Interaction details
    interaction_type = Column(String, nullable=False)  # view, follow, unfollow
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Additional data
    extra_data = Column(JSON)
    
    # Relationships
    user = relationship("User", back_populates="signal_interactions")
    signal = relationship("Signal", back_populates="interactions")


class PerformanceMetrics(Base):
    """Performance tracking for signals and overall platform."""
    __tablename__ = "performance_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Time period
    date = Column(DateTime, nullable=False, index=True)
    period_type = Column(String, nullable=False)  # daily, weekly, monthly
    
    # Signal metrics
    total_signals = Column(Integer, default=0)
    successful_signals = Column(Integer, default=0)
    failed_signals = Column(Integer, default=0)
    pending_signals = Column(Integer, default=0)
    
    # Performance metrics
    win_rate = Column(Float, default=0.0)
    avg_risk_reward = Column(Float, default=0.0)
    total_pips = Column(Float, default=0.0)
    avg_pips_per_signal = Column(Float, default=0.0)
    
    # User metrics
    total_users = Column(Integer, default=0)
    active_subscribers = Column(Integer, default=0)
    trial_users = Column(Integer, default=0)
    
    # Revenue metrics
    total_revenue = Column(Float, default=0.0)
    new_subscriptions = Column(Integer, default=0)
    cancelled_subscriptions = Column(Integer, default=0)
    
    # Tracking
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class SystemLog(Base):
    """System logs for monitoring and debugging."""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Log details
    level = Column(String, nullable=False, index=True)  # INFO, WARNING, ERROR, CRITICAL
    message = Column(Text, nullable=False)
    module = Column(String, index=True)
    function = Column(String)
    
    # Context
    user_id = Column(Integer, ForeignKey("users.id"))
    signal_id = Column(Integer, ForeignKey("signals.id"))
    extra_data = Column(JSON)
    
    # Timing
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_log_level_time', level, timestamp),
        Index('idx_log_module_time', module, timestamp),
    )
