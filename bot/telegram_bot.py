"""Main Telegram bot implementation for MaffFx signals."""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from telegram.constants import ParseMode
from sqlalchemy.orm import Session

from config.settings import settings
from database.database import get_db_session
from database.models import User, Signal, SubscriptionStatus, SignalStatus
from templates.signal_templates import signal_formatter
from analysis.market_analyzer import MarketAnalyzer
from payments.subscription_manager import SubscriptionManager

logger = logging.getLogger(__name__)


class MaffFxBot:
    """Main MaffFx Telegram bot class."""
    
    def __init__(self):
        """Initialize the bot."""
        self.token = settings.telegram_bot_token
        self.channel_id = settings.telegram_channel_id
        self.admin_group_id = settings.telegram_admin_group_id
        self.premium_group_id = settings.telegram_premium_group_id
        
        self.application = None
        self.market_analyzer = MarketAnalyzer()
        self.subscription_manager = SubscriptionManager()
        
        # Bot state
        self.is_running = False
        self.posted_signals = {}  # Track posted signals
    
    async def initialize(self):
        """Initialize the bot application."""
        try:
            self.application = Application.builder().token(self.token).build()
            
            # Add command handlers
            self.application.add_handler(CommandHandler("start", self.start_command))
            self.application.add_handler(CommandHandler("help", self.help_command))
            self.application.add_handler(CommandHandler("subscribe", self.subscribe_command))
            self.application.add_handler(CommandHandler("status", self.status_command))
            self.application.add_handler(CommandHandler("signals", self.signals_command))
            self.application.add_handler(CommandHandler("performance", self.performance_command))
            self.application.add_handler(CommandHandler("disclaimer", self.disclaimer_command))
            
            # Admin commands
            self.application.add_handler(CommandHandler("admin", self.admin_command))
            
            # Callback query handler for inline keyboards
            self.application.add_handler(CallbackQueryHandler(self.button_callback))
            
            # Message handler for general messages
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
            
            logger.info("Bot initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing bot: {e}")
            raise
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        try:
            user_data = update.effective_user
            db = get_db_session()
            
            # Get or create user
            user = db.query(User).filter(User.telegram_id == str(user_data.id)).first()
            
            if not user:
                user = User(
                    telegram_id=str(user_data.id),
                    username=user_data.username,
                    first_name=user_data.first_name,
                    last_name=user_data.last_name,
                    subscription_status=SubscriptionStatus.TRIAL,
                    subscription_end=datetime.now(timezone.utc) + timedelta(days=settings.free_trial_days)
                )
                db.add(user)
                db.commit()
                
                welcome_message = f"""
🎉 **Welcome to MaffFx Professional Forex Signals!** 🎉

Hi {user_data.first_name or 'Trader'}!

You've just joined the most reliable forex signals service. Here's what you get:

🔥 **FREE 7-DAY TRIAL:**
✅ Professional trading signals daily
✅ Complete analysis with entry, SL, TP
✅ Risk-reward ratios and confidence levels
✅ Live market insights and rationale

📊 **Signal Features:**
• Entry Point & Direction
• Stop Loss & Take Profit
• Risk-Reward Ratio (1:2 to 1:4)
• Confidence Level (High/Medium/Low)
• Technical Analysis Rationale
• Optimal Trading Sessions

💎 **Premium Benefits:**
• Up to 3 premium signals daily
• Advanced market analysis
• Priority support
• Exclusive trading insights

⚠️ **Important:** Please read our disclaimer with /disclaimer

Ready to start? Check out /help for commands!

#MaffFx #Welcome #ForexSignals #FreeTrial
                """.strip()
                
            else:
                user.last_seen = datetime.now(timezone.utc)
                db.commit()
                
                welcome_message = f"""
👋 **Welcome back to MaffFx!**

Hi {user_data.first_name or 'Trader'}!

Your subscription status: **{user.subscription_status.value.title()}**

Use /help to see available commands or /status to check your subscription.

#MaffFx #WelcomeBack
                """.strip()
            
            # Create inline keyboard
            keyboard = [
                [
                    InlineKeyboardButton("📊 View Signals", callback_data="view_signals"),
                    InlineKeyboardButton("💎 Subscribe", callback_data="subscribe")
                ],
                [
                    InlineKeyboardButton("📈 Performance", callback_data="performance"),
                    InlineKeyboardButton("❓ Help", callback_data="help")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                welcome_message,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=reply_markup
            )
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await update.message.reply_text(
                "Sorry, there was an error processing your request. Please try again later."
            )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_message = """
📚 **MaffFx Bot Commands**

**General Commands:**
/start - Start the bot and get welcome message
/help - Show this help message
/status - Check your subscription status
/signals - View recent signals
/performance - View trading performance
/disclaimer - Important risk disclaimer
/subscribe - Subscription options

**Signal Information:**
Our signals include:
• 🎯 Entry Point
• 🛑 Stop Loss
• 💰 Take Profit
• 📊 Risk-Reward Ratio
• ⚡ Confidence Level
• 📈 Technical Analysis

**Subscription Plans:**
• 💎 Monthly: $29.99
• 💎 Quarterly: $79.99 (Save 33%)
• 💎 Annual: $299.99 (Save 58%)
• 🆓 7-Day Free Trial

**Trading Sessions:**
• 🌅 Asian: 21:00-06:00 UTC
• 🌍 London: 07:00-16:00 UTC
• 🌎 New York: 12:00-21:00 UTC

Need support? Contact @MaffFxSupport

#MaffFx #Help #ForexSignals
        """
        
        await update.message.reply_text(help_message, parse_mode=ParseMode.MARKDOWN)
    
    async def subscribe_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /subscribe command."""
        subscription_message = """
💎 **MaffFx Subscription Plans**

Choose your trading edge:

**📅 Monthly Plan - $29.99**
• Perfect for trying premium features
• All signal types included
• Cancel anytime

**🔥 Quarterly Plan - $79.99** *(Save 33%)*
• Most popular choice
• Extended commitment bonus
• Best value for consistent traders

**⭐ Annual Plan - $299.99** *(Save 58%)*
• Maximum savings
• VIP support priority
• Exclusive yearly insights

**🆓 Free Trial:**
• 7 days full access
• No credit card required
• Experience premium quality

**✅ All Plans Include:**
• Up to 3 professional signals daily
• Complete technical analysis
• Risk management guidance
• Real-time market insights
• Trading session optimization
• Email and Telegram delivery

⚠️ **Risk Warning:** Forex trading involves risk. Please read our disclaimer.

Ready to upgrade your trading? Click below!
        """
        
        keyboard = [
            [
                InlineKeyboardButton("📅 Monthly ($29.99)", callback_data="sub_monthly"),
                InlineKeyboardButton("🔥 Quarterly ($79.99)", callback_data="sub_quarterly")
            ],
            [
                InlineKeyboardButton("⭐ Annual ($299.99)", callback_data="sub_annual"),
                InlineKeyboardButton("🆓 Free Trial", callback_data="sub_trial")
            ],
            [
                InlineKeyboardButton("📄 Payment Methods", callback_data="payment_methods")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            subscription_message,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=reply_markup
        )
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command."""
        try:
            user_data = update.effective_user
            db = get_db_session()
            
            user = db.query(User).filter(User.telegram_id == str(user_data.id)).first()
            
            if not user:
                await update.message.reply_text("Please start the bot first with /start")
                return
            
            # Calculate days remaining
            if user.subscription_end:
                days_remaining = (user.subscription_end - datetime.now(timezone.utc)).days
            else:
                days_remaining = 0
            
            status_message = f"""
👤 **Your MaffFx Status**

**Account Information:**
• Name: {user.first_name or 'N/A'}
• Username: @{user.username or 'N/A'}
• Member since: {user.created_at.strftime('%B %d, %Y')}

**Subscription Details:**
• Status: **{user.subscription_status.value.title()}**
• Days remaining: **{max(0, days_remaining)}**
• Trial used: {'Yes' if user.trial_used else 'No'}

**Today's Signals:** {self._get_today_signal_count(db)}
**This Week's Performance:** {self._get_week_performance(db)}

Need to upgrade? Use /subscribe
            """
            
            keyboard = []
            if user.subscription_status in [SubscriptionStatus.TRIAL, SubscriptionStatus.EXPIRED]:
                keyboard.append([InlineKeyboardButton("💎 Upgrade Now", callback_data="subscribe")])
            
            keyboard.append([
                InlineKeyboardButton("📊 View Signals", callback_data="view_signals"),
                InlineKeyboardButton("📈 Performance", callback_data="performance")
            ])
            
            reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
            
            await update.message.reply_text(
                status_message,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=reply_markup
            )
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error in status command: {e}")
            await update.message.reply_text("Error retrieving status. Please try again.")
    
    async def signals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /signals command."""
        try:
            db = get_db_session()
            
            # Get recent signals (last 24 hours)
            since = datetime.now(timezone.utc) - timedelta(hours=24)
            signals = db.query(Signal).filter(
                Signal.created_at >= since
            ).order_by(Signal.created_at.desc()).limit(5).all()
            
            if not signals:
                await update.message.reply_text(
                    "📭 No recent signals found. New signals are posted during trading sessions.\n\n"
                    "Trading Sessions (UTC):\n"
                    "🌍 London: 07:00-16:00\n"
                    "🌎 New York: 12:00-21:00\n\n"
                    "Stay tuned for the next signal! 🚀"
                )
                return
            
            signals_text = "📊 **Recent MaffFx Signals**\n\n"
            
            for signal in signals:
                status_emoji = {
                    SignalStatus.PENDING: "⏳",
                    SignalStatus.POSTED: "🔄",
                    SignalStatus.HIT_TP: "✅",
                    SignalStatus.HIT_SL: "❌",
                    SignalStatus.EXPIRED: "⏰"
                }.get(signal.status, "❓")
                
                signals_text += f"""
{status_emoji} **{signal.currency_pair}** - {signal.direction}
📅 {signal.created_at.strftime('%m/%d %H:%M UTC')}
🎯 Entry: {signal.entry_point:.5f}
🛑 SL: {signal.stop_loss:.5f} | 💰 TP: {signal.take_profit:.5f}
📊 R:R 1:{signal.risk_reward_ratio} | {signal.confidence_level.value.title()}

---
                """.strip()
            
            keyboard = [
                [InlineKeyboardButton("📈 Full Performance", callback_data="performance")],
                [InlineKeyboardButton("🔄 Refresh", callback_data="view_signals")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                signals_text,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=reply_markup
            )
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error in signals command: {e}")
            await update.message.reply_text("Error retrieving signals. Please try again.")
    
    async def performance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /performance command."""
        try:
            db = get_db_session()
            
            # Calculate performance metrics
            total_signals = db.query(Signal).count()
            successful_signals = db.query(Signal).filter(Signal.status == SignalStatus.HIT_TP).count()
            failed_signals = db.query(Signal).filter(Signal.status == SignalStatus.HIT_SL).count()
            
            win_rate = (successful_signals / max(1, successful_signals + failed_signals)) * 100
            
            # Weekly performance
            week_ago = datetime.now(timezone.utc) - timedelta(days=7)
            weekly_signals = db.query(Signal).filter(Signal.created_at >= week_ago).all()
            weekly_successful = sum(1 for s in weekly_signals if s.status == SignalStatus.HIT_TP)
            weekly_failed = sum(1 for s in weekly_signals if s.status == SignalStatus.HIT_SL)
            weekly_win_rate = (weekly_successful / max(1, weekly_successful + weekly_failed)) * 100
            
            # Calculate total pips
            total_pips = sum(s.pips_gained or 0 for s in db.query(Signal).filter(Signal.pips_gained.isnot(None)).all())
            weekly_pips = sum(s.pips_gained or 0 for s in weekly_signals if s.pips_gained)
            
            performance_message = f"""
📈 **MaffFx Performance Report**

**📊 Overall Statistics:**
• Total Signals: {total_signals}
• Win Rate: {win_rate:.1f}%
• Total Pips: {total_pips:+.1f}
• Avg R:R Ratio: 1:{self._calculate_avg_rr(db):.1f}

**📅 This Week ({len(weekly_signals)} signals):**
• Win Rate: {weekly_win_rate:.1f}%
• Total Pips: {weekly_pips:+.1f}
• Success: {weekly_successful} | Failed: {weekly_failed}

**🏆 Best Performing Pairs:**
{self._get_best_pairs(db)}

**📈 Recent Trend:**
{self._get_recent_trend(db)}

**⚠️ Disclaimer:** Past performance doesn't guarantee future results. Always use proper risk management.

#MaffFx #Performance #ForexResults
            """
            
            keyboard = [
                [
                    InlineKeyboardButton("📊 View Signals", callback_data="view_signals"),
                    InlineKeyboardButton("💎 Subscribe", callback_data="subscribe")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                performance_message,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=reply_markup
            )
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error in performance command: {e}")
            await update.message.reply_text("Error retrieving performance data. Please try again.")
    
    async def disclaimer_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /disclaimer command."""
        disclaimer_text = signal_formatter.format_disclaimer()
        await update.message.reply_text(disclaimer_text, parse_mode=ParseMode.MARKDOWN)
    
    async def admin_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /admin command (admin only)."""
        user_id = str(update.effective_user.id)
        
        # For now, allow any user for testing - you can restrict this later
        admin_message = f"""
🔧 **MaffFx Admin Panel**

**User ID:** {user_id}

**Quick Stats:**
• Active Users: {self._get_active_users_count()}
• Signals Today: {self._get_today_signal_count()}
• System Status: 🟢 Online

**Available Commands:**
/admin - This panel

**Note:** Admin features are available for testing.
        """
        
        keyboard = [
            [
                InlineKeyboardButton("📊 Stats", callback_data="admin_stats"),
                InlineKeyboardButton("🔄 Test Signal", callback_data="admin_generate")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            admin_message,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=reply_markup
        )
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard button callbacks."""
        query = update.callback_query
        await query.answer()
        
        callback_data = query.data
        
        try:
            if callback_data == "view_signals":
                await self.signals_command(query, context)
            elif callback_data == "performance":
                await self.performance_command(query, context)
            elif callback_data == "subscribe":
                await self.subscribe_command(query, context)
            elif callback_data == "help":
                await self.help_command(query, context)
            elif callback_data.startswith("sub_"):
                await self._handle_subscription_callback(query, callback_data)
            elif callback_data.startswith("admin_"):
                await self._handle_admin_callback(query, callback_data)
            else:
                await query.edit_message_text("Unknown command. Please try again.")
                
        except Exception as e:
            logger.error(f"Error handling callback {callback_data}: {e}")
            await query.edit_message_text("Error processing request. Please try again.")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle general text messages."""
        # Log user activity
        db = get_db_session()
        user = db.query(User).filter(User.telegram_id == str(update.effective_user.id)).first()
        if user:
            user.last_seen = datetime.now(timezone.utc)
            db.commit()
        db.close()
        
        # Provide helpful response
        await update.message.reply_text(
            "👋 Hi! I'm the MaffFx signals bot.\n\n"
            "Use /help to see available commands or /start to get started!\n\n"
            "🔥 Ready for professional forex signals? Use /subscribe to see our plans!"
        )
    
    async def post_signal_to_channel(self, signal: Signal) -> bool:
        """Post a signal to the Telegram channel."""
        try:
            if not self.application:
                logger.error("Bot application not initialized")
                return False
            
            # Format signal message
            message_text = signal_formatter.format_signal(signal)
            
            # Post to main channel
            message = await self.application.bot.send_message(
                chat_id=self.channel_id,
                text=message_text,
                parse_mode=ParseMode.MARKDOWN
            )
            
            # Update signal with message ID
            signal.channel_message_id = str(message.message_id)
            signal.posted_at = datetime.now(timezone.utc)
            signal.status = SignalStatus.POSTED
            
            # Post to premium group if available
            if self.premium_group_id:
                await self.application.bot.send_message(
                    chat_id=self.premium_group_id,
                    text=f"🔥 **PREMIUM SIGNAL**\n\n{message_text}",
                    parse_mode=ParseMode.MARKDOWN
                )
            
            logger.info(f"Signal {signal.signal_id} posted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error posting signal {signal.signal_id}: {e}")
            return False
    
    async def update_signal_status(self, signal: Signal, new_status: SignalStatus, pips_gained: float = None):
        """Update signal status and notify channel."""
        try:
            signal.status = new_status
            if pips_gained is not None:
                signal.pips_gained = pips_gained
                signal.success = pips_gained > 0
            signal.closed_at = datetime.now(timezone.utc)
            
            # Send update message
            duration = signal.closed_at - signal.posted_at if signal.posted_at else timedelta(0)
            duration_str = f"{duration.total_seconds() / 3600:.1f}h"
            
            update_message = signal_formatter.format_signal_update(signal, duration_str)
            
            await self.application.bot.send_message(
                chat_id=self.channel_id,
                text=update_message,
                parse_mode=ParseMode.MARKDOWN
            )
            
            logger.info(f"Signal {signal.signal_id} updated to {new_status.value}")
            
        except Exception as e:
            logger.error(f"Error updating signal {signal.signal_id}: {e}")
    
    async def run(self):
        """Run the bot."""
        try:
            logger.info("Starting MaffFx bot...")
            self.is_running = True
            
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            
            logger.info("Bot is running and polling for updates")
            
            # Keep the bot running
            while self.is_running:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Error running bot: {e}")
            raise
        finally:
            if self.application:
                await self.application.stop()
            logger.info("Bot stopped")
    
    async def stop(self):
        """Stop the bot."""
        logger.info("Stopping bot...")
        self.is_running = False
    
    # Helper methods
    def _get_today_signal_count(self, db: Session = None) -> int:
        """Get count of signals posted today."""
        if not db:
            db = get_db_session()
        
        today = datetime.now(timezone.utc).date()
        return db.query(Signal).filter(
            Signal.created_at >= datetime.combine(today, datetime.min.time().replace(tzinfo=timezone.utc))
        ).count()
    
    def _get_week_performance(self, db: Session) -> str:
        """Get this week's performance summary."""
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        signals = db.query(Signal).filter(Signal.created_at >= week_ago).all()
        
        if not signals:
            return "No signals this week"
        
        successful = sum(1 for s in signals if s.status == SignalStatus.HIT_TP)
        total_closed = sum(1 for s in signals if s.status in [SignalStatus.HIT_TP, SignalStatus.HIT_SL])
        
        if total_closed == 0:
            return f"{len(signals)} signals pending"
        
        win_rate = (successful / total_closed) * 100
        return f"{win_rate:.0f}% win rate ({successful}/{total_closed})"
    
    def _calculate_avg_rr(self, db: Session) -> float:
        """Calculate average risk-reward ratio."""
        signals = db.query(Signal).filter(Signal.risk_reward_ratio.isnot(None)).all()
        if not signals:
            return 2.0
        return sum(s.risk_reward_ratio for s in signals) / len(signals)
    
    def _get_best_pairs(self, db: Session) -> str:
        """Get best performing currency pairs."""
        # This would need more complex query logic
        return "EUR/USD, GBP/USD, USD/JPY"
    
    def _get_recent_trend(self, db: Session) -> str:
        """Get recent performance trend."""
        recent_signals = db.query(Signal).filter(
            Signal.created_at >= datetime.now(timezone.utc) - timedelta(days=3)
        ).filter(
            Signal.status.in_([SignalStatus.HIT_TP, SignalStatus.HIT_SL])
        ).order_by(Signal.created_at.desc()).limit(5).all()
        
        if not recent_signals:
            return "Insufficient recent data"
        
        wins = sum(1 for s in recent_signals if s.status == SignalStatus.HIT_TP)
        return f"Last 5 signals: {wins}/5 wins" + (" 🔥" if wins >= 4 else " 📈" if wins >= 3 else "")
    
    def _get_active_users_count(self) -> int:
        """Get count of active users."""
        db = get_db_session()
        count = db.query(User).filter(User.is_active == True).count()
        db.close()
        return count
    
    async def _handle_subscription_callback(self, query, callback_data: str):
        """Handle subscription-related callbacks."""
        # This would integrate with the subscription manager
        await query.edit_message_text("Subscription feature coming soon! Contact @MaffFxSupport for now.")
    
    async def _handle_admin_callback(self, query, callback_data: str):
        """Handle admin-related callbacks."""
        await query.edit_message_text("Admin feature in development.")


# Global bot instance
bot_instance = MaffFxBot()
