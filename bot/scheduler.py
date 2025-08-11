"""Automated signal generation and posting scheduler."""

import asyncio
import logging
from datetime import datetime, timezone, time, timedelta
from typing import List, Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session

from config.settings import settings
from database.database import get_db_session
from database.models import Signal, SignalStatus, User, SubscriptionStatus, PerformanceMetrics
from analysis.market_analyzer import MarketAnalyzer
from bot.telegram_bot import bot_instance
from templates.signal_templates import signal_formatter

logger = logging.getLogger(__name__)


class SignalScheduler:
    """Automated signal generation and posting scheduler."""
    
    def __init__(self):
        """Initialize the scheduler."""
        self.scheduler = AsyncIOScheduler()
        self.market_analyzer = MarketAnalyzer()
        self.is_running = False
        
        # Trading session times (UTC)
        self.london_start = self._parse_time(settings.london_session_start)
        self.london_end = self._parse_time(settings.london_session_end)
        self.ny_start = self._parse_time(settings.ny_session_start)
        self.ny_end = self._parse_time(settings.ny_session_end)
    
    def _parse_time(self, time_str: str) -> time:
        """Parse time string to time object."""
        return datetime.strptime(time_str, "%H:%M").time()
    
    async def start(self):
        """Start the scheduler."""
        try:
            logger.info("Starting signal scheduler...")
            
            # Schedule signal generation during trading sessions
            self._schedule_signal_generation()
            
            # Schedule signal monitoring and updates
            self._schedule_signal_monitoring()
            
            # Schedule daily tasks
            self._schedule_daily_tasks()
            
            # Schedule weekly tasks
            self._schedule_weekly_tasks()
            
            self.scheduler.start()
            self.is_running = True
            
            logger.info("Signal scheduler started successfully")
            
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            raise
    
    async def stop(self):
        """Stop the scheduler."""
        logger.info("Stopping signal scheduler...")
        self.scheduler.shutdown()
        self.is_running = False
        logger.info("Signal scheduler stopped")
    
    def _schedule_signal_generation(self):
        """Schedule signal generation during trading sessions."""
        # London session signals (8:00, 10:00, 13:00 UTC)
        self.scheduler.add_job(
            self.generate_and_post_signal,
            CronTrigger(hour=8, minute=0, day_of_week='mon-fri'),
            id='london_signal_1',
            name='London Morning Signal'
        )
        
        self.scheduler.add_job(
            self.generate_and_post_signal,
            CronTrigger(hour=10, minute=0, day_of_week='mon-fri'),
            id='london_signal_2',
            name='London Mid-Morning Signal'
        )
        
        self.scheduler.add_job(
            self.generate_and_post_signal,
            CronTrigger(hour=13, minute=0, day_of_week='mon-fri'),
            id='london_ny_overlap',
            name='London-NY Overlap Signal'
        )
        
        # New York session signals (14:00, 16:00, 19:00 UTC)
        self.scheduler.add_job(
            self.generate_and_post_signal,
            CronTrigger(hour=14, minute=0, day_of_week='mon-fri'),
            id='ny_signal_1',
            name='NY Early Signal'
        )
        
        self.scheduler.add_job(
            self.generate_and_post_signal,
            CronTrigger(hour=16, minute=0, day_of_week='mon-fri'),
            id='ny_signal_2',
            name='NY Afternoon Signal'
        )
        
        # Additional evening signal
        self.scheduler.add_job(
            self.generate_and_post_signal,
            CronTrigger(hour=19, minute=0, day_of_week='mon-fri'),
            id='ny_evening',
            name='NY Evening Signal'
        )
    
    def _schedule_signal_monitoring(self):
        """Schedule signal monitoring and updates."""
        # Monitor signals every 30 minutes during trading hours
        self.scheduler.add_job(
            self.monitor_signals,
            IntervalTrigger(minutes=30),
            id='signal_monitoring',
            name='Signal Monitoring'
        )
        
        # Check for expired signals every hour
        self.scheduler.add_job(
            self.check_expired_signals,
            IntervalTrigger(hours=1),
            id='expired_signals',
            name='Expired Signals Check'
        )
    
    def _schedule_daily_tasks(self):
        """Schedule daily maintenance tasks."""
        # Daily performance summary at 21:00 UTC (end of NY session)
        self.scheduler.add_job(
            self.post_daily_summary,
            CronTrigger(hour=21, minute=0, day_of_week='mon-fri'),
            id='daily_summary',
            name='Daily Performance Summary'
        )
        
        # Daily disclaimer at 7:00 UTC (start of London session)
        self.scheduler.add_job(
            self.post_daily_disclaimer,
            CronTrigger(hour=7, minute=0, day_of_week='mon-fri'),
            id='daily_disclaimer',
            name='Daily Disclaimer'
        )
        
        # Database cleanup at 2:00 UTC
        self.scheduler.add_job(
            self.cleanup_database,
            CronTrigger(hour=2, minute=0),
            id='database_cleanup',
            name='Database Cleanup'
        )
    
    def _schedule_weekly_tasks(self):
        """Schedule weekly tasks."""
        # Weekly performance report on Sunday at 20:00 UTC
        self.scheduler.add_job(
            self.post_weekly_report,
            CronTrigger(day_of_week='sun', hour=20, minute=0),
            id='weekly_report',
            name='Weekly Performance Report'
        )
        
        # Subscription reminders on Monday at 9:00 UTC
        self.scheduler.add_job(
            self.send_subscription_reminders,
            CronTrigger(day_of_week='mon', hour=9, minute=0),
            id='subscription_reminders',
            name='Subscription Reminders'
        )
    
    async def generate_and_post_signal(self):
        """Generate and post a new trading signal."""
        try:
            logger.info("Starting signal generation...")
            
            # Check if we've already posted enough signals today
            db = get_db_session()
            today = datetime.now(timezone.utc).date()
            today_signals = db.query(Signal).filter(
                Signal.created_at >= datetime.combine(today, datetime.min.time().replace(tzinfo=timezone.utc))
            ).count()
            
            if today_signals >= settings.signals_per_day:
                logger.info(f"Daily signal limit reached ({today_signals}/{settings.signals_per_day})")
                db.close()
                return
            
            # Check if it's trading hours
            if not self._is_trading_hours():
                logger.info("Outside trading hours, skipping signal generation")
                db.close()
                return
            
            # Generate signals for all currency pairs
            signals = await self.market_analyzer.scan_all_pairs()
            
            if not signals:
                logger.info("No qualifying signals found")
                db.close()
                return
            
            # Select the best signal
            best_signal = signals[0]
            
            # Save signal to database
            db.add(best_signal)
            db.commit()
            db.refresh(best_signal)
            
            # Post signal to Telegram
            success = await bot_instance.post_signal_to_channel(best_signal)
            
            if success:
                # Update signal status in database
                best_signal.status = SignalStatus.POSTED
                best_signal.posted_at = datetime.now(timezone.utc)
                db.commit()
                
                logger.info(f"Successfully generated and posted signal: {best_signal.signal_id}")
            else:
                logger.error(f"Failed to post signal: {best_signal.signal_id}")
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error in signal generation: {e}")
    
    async def monitor_signals(self):
        """Monitor active signals for hits/stops."""
        try:
            db = get_db_session()
            
            # Get all active signals
            active_signals = db.query(Signal).filter(
                Signal.status == SignalStatus.POSTED
            ).all()
            
            for signal in active_signals:
                try:
                    # Get current price for the currency pair
                    current_data = await self.market_analyzer._get_market_data(
                        signal.currency_pair, "1M", 1
                    )
                    
                    if current_data is None or current_data.empty:
                        continue
                    
                    current_price = current_data['close'].iloc[-1]
                    
                    # Check if TP or SL hit
                    hit_tp = False
                    hit_sl = False
                    
                    if signal.direction.upper() == 'BUY':
                        hit_tp = current_price >= signal.take_profit
                        hit_sl = current_price <= signal.stop_loss
                    else:  # SELL
                        hit_tp = current_price <= signal.take_profit
                        hit_sl = current_price >= signal.stop_loss
                    
                    if hit_tp:
                        pips_gained = self._calculate_pips_gained(signal, current_price, True)
                        signal.status = SignalStatus.HIT_TP
                        signal.actual_exit = current_price
                        signal.pips_gained = pips_gained
                        signal.success = True
                        signal.closed_at = datetime.now(timezone.utc)
                        
                        await bot_instance.update_signal_status(signal, SignalStatus.HIT_TP, pips_gained)
                        logger.info(f"Signal {signal.signal_id} hit TP: +{pips_gained:.1f} pips")
                        
                    elif hit_sl:
                        pips_gained = self._calculate_pips_gained(signal, current_price, False)
                        signal.status = SignalStatus.HIT_SL
                        signal.actual_exit = current_price
                        signal.pips_gained = pips_gained
                        signal.success = False
                        signal.closed_at = datetime.now(timezone.utc)
                        
                        await bot_instance.update_signal_status(signal, SignalStatus.HIT_SL, pips_gained)
                        logger.info(f"Signal {signal.signal_id} hit SL: {pips_gained:.1f} pips")
                    
                except Exception as e:
                    logger.error(f"Error monitoring signal {signal.signal_id}: {e}")
                    continue
            
            db.commit()
            db.close()
            
        except Exception as e:
            logger.error(f"Error in signal monitoring: {e}")
    
    async def check_expired_signals(self):
        """Check for and expire old signals."""
        try:
            db = get_db_session()
            
            now = datetime.now(timezone.utc)
            expired_signals = db.query(Signal).filter(
                Signal.status == SignalStatus.POSTED,
                Signal.expires_at <= now
            ).all()
            
            for signal in expired_signals:
                signal.status = SignalStatus.EXPIRED
                signal.closed_at = now
                
                await bot_instance.update_signal_status(signal, SignalStatus.EXPIRED)
                logger.info(f"Signal {signal.signal_id} expired")
            
            db.commit()
            db.close()
            
        except Exception as e:
            logger.error(f"Error checking expired signals: {e}")
    
    async def post_daily_summary(self):
        """Post daily performance summary."""
        try:
            db = get_db_session()
            
            # Calculate today's performance
            today = datetime.now(timezone.utc).date()
            today_start = datetime.combine(today, datetime.min.time().replace(tzinfo=timezone.utc))
            
            today_signals = db.query(Signal).filter(Signal.created_at >= today_start).all()
            
            if not today_signals:
                db.close()
                return
            
            successful = sum(1 for s in today_signals if s.status == SignalStatus.HIT_TP)
            failed = sum(1 for s in today_signals if s.status == SignalStatus.HIT_SL)
            pending = sum(1 for s in today_signals if s.status == SignalStatus.POSTED)
            
            total_pips = sum(s.pips_gained or 0 for s in today_signals if s.pips_gained)
            win_rate = (successful / max(1, successful + failed)) * 100
            
            # Get weekly stats
            week_ago = datetime.now(timezone.utc) - timedelta(days=7)
            weekly_signals = db.query(Signal).filter(Signal.created_at >= week_ago).all()
            weekly_successful = sum(1 for s in weekly_signals if s.status == SignalStatus.HIT_TP)
            weekly_failed = sum(1 for s in weekly_signals if s.status == SignalStatus.HIT_SL)
            weekly_win_rate = (weekly_successful / max(1, weekly_successful + weekly_failed)) * 100
            weekly_pips = sum(s.pips_gained or 0 for s in weekly_signals if s.pips_gained)
            
            # Find best signal
            best_signal = max(
                (s for s in today_signals if s.pips_gained and s.pips_gained > 0),
                key=lambda s: s.pips_gained,
                default=None
            )
            
            performance_stats = {
                'date': today.strftime('%B %d, %Y'),
                'total_signals': len(today_signals),
                'successful': successful,
                'failed': failed,
                'pending': pending,
                'win_rate': f"{win_rate:.0f}",
                'total_pips': f"{total_pips:+.1f}",
                'avg_ratio': f"{sum(s.risk_reward_ratio for s in today_signals) / len(today_signals):.1f}",
                'best_pair': best_signal.currency_pair if best_signal else "N/A",
                'best_pips': f"{best_signal.pips_gained:.1f}" if best_signal else "0",
                'weekly_win_rate': f"{weekly_win_rate:.0f}",
                'weekly_pips': f"{weekly_pips:+.1f}"
            }
            
            summary_message = signal_formatter.format_daily_summary(today_signals, performance_stats)
            
            await bot_instance.application.bot.send_message(
                chat_id=settings.telegram_channel_id,
                text=summary_message,
                parse_mode='Markdown'
            )
            
            logger.info("Daily summary posted successfully")
            db.close()
            
        except Exception as e:
            logger.error(f"Error posting daily summary: {e}")
    
    async def post_daily_disclaimer(self):
        """Post daily disclaimer message."""
        try:
            disclaimer_message = signal_formatter.format_disclaimer()
            
            await bot_instance.application.bot.send_message(
                chat_id=settings.telegram_channel_id,
                text=disclaimer_message,
                parse_mode='Markdown'
            )
            
            logger.info("Daily disclaimer posted")
            
        except Exception as e:
            logger.error(f"Error posting daily disclaimer: {e}")
    
    async def post_weekly_report(self):
        """Post weekly performance report."""
        try:
            # Implement weekly report logic
            logger.info("Weekly report feature to be implemented")
            
        except Exception as e:
            logger.error(f"Error posting weekly report: {e}")
    
    async def send_subscription_reminders(self):
        """Send subscription renewal reminders."""
        try:
            db = get_db_session()
            
            # Find users with expiring subscriptions (3 days warning)
            warning_date = datetime.now(timezone.utc) + timedelta(days=3)
            expiring_users = db.query(User).filter(
                User.subscription_end <= warning_date,
                User.subscription_status == SubscriptionStatus.ACTIVE
            ).all()
            
            for user in expiring_users:
                days_left = (user.subscription_end - datetime.now(timezone.utc)).days
                reminder_message = signal_formatter.format_subscription_reminder(
                    user.first_name or "Trader", days_left
                )
                
                try:
                    await bot_instance.application.bot.send_message(
                        chat_id=user.telegram_id,
                        text=reminder_message,
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.warning(f"Failed to send reminder to user {user.telegram_id}: {e}")
            
            logger.info(f"Sent subscription reminders to {len(expiring_users)} users")
            db.close()
            
        except Exception as e:
            logger.error(f"Error sending subscription reminders: {e}")
    
    async def cleanup_database(self):
        """Clean up old database records."""
        try:
            db = get_db_session()
            
            # Delete old system logs (older than 30 days)
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
            
            # Archive old signals (older than 90 days) - implement as needed
            old_signals_cutoff = datetime.now(timezone.utc) - timedelta(days=90)
            
            logger.info("Database cleanup completed")
            db.close()
            
        except Exception as e:
            logger.error(f"Error in database cleanup: {e}")
    
    def _is_trading_hours(self) -> bool:
        """Check if current time is within trading hours."""
        now_utc = datetime.now(timezone.utc).time()
        
        # Check if it's a weekday
        if datetime.now(timezone.utc).weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Check London session
        if self.london_start <= now_utc <= self.london_end:
            return True
        
        # Check New York session
        if self.ny_start <= now_utc <= self.ny_end:
            return True
        
        return False
    
    def _calculate_pips_gained(self, signal: Signal, exit_price: float, hit_tp: bool) -> float:
        """Calculate pips gained/lost for a signal."""
        try:
            # Get pip value for the currency pair
            pip_value = 0.0001  # Default for most pairs
            if 'JPY' in signal.currency_pair:
                pip_value = 0.01
            
            if signal.direction.upper() == 'BUY':
                pips = (exit_price - signal.entry_point) / pip_value
            else:  # SELL
                pips = (signal.entry_point - exit_price) / pip_value
            
            return round(pips, 1)
            
        except Exception as e:
            logger.error(f"Error calculating pips for signal {signal.signal_id}: {e}")
            return 0.0


# Global scheduler instance
scheduler_instance = SignalScheduler()
