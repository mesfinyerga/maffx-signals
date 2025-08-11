"""Professional signal message templates for MaffFx Telegram channel."""

from datetime import datetime
from typing import Dict, Any, Optional
from jinja2 import Template
from database.models import Signal, ConfidenceLevel


class SignalFormatter:
    """Format trading signals for Telegram messages."""
    
    # Emoji mapping for visual appeal
    EMOJI_MAP = {
        'BUY': '🟢',
        'SELL': '🔴',
        'high': '🔥',
        'medium': '⚡',
        'low': '💡',
        'entry': '🎯',
        'stop_loss': '🛑',
        'take_profit': '💰',
        'ratio': '📊',
        'time': '⏰',
        'pair': '💱',
        'analysis': '📈'
    }
    
    def __init__(self):
        """Initialize the signal formatter."""
        self.signal_template = self._create_signal_template()
        self.update_template = self._create_update_template()
        self.disclaimer_template = self._create_disclaimer_template()
    
    def _create_signal_template(self) -> Template:
        """Create the main signal message template."""
        template_str = """
🚨 **MAFFX FOREX SIGNAL** 🚨

{{ emoji_direction }} **{{ direction }} {{ currency_pair }}** {{ emoji_direction }}
📊 **Timeframe:** {{ timeframe }}
{{ emoji_confidence }} **Confidence:** {{ confidence_level.upper() }}

{{ emoji_entry }} **Entry Point:** {{ entry_point }}
{{ emoji_stop_loss }} **Stop Loss:** {{ stop_loss }}
{{ emoji_take_profit }} **Take Profit:** {{ take_profit }}

📊 **Risk-Reward Ratio:** 1:{{ risk_reward_ratio }}
⏰ **Session:** {{ market_session.title() }}

📈 **Analysis:**
{{ rationale }}

{% if indicators %}
🔍 **Technical Indicators:**
{% for indicator, value in indicators.items() %}
• **{{ indicator }}:** {{ value }}
{% endfor %}
{% endif %}

⚠️ **Risk Warning:** Trading involves risk. Never risk more than you can afford to lose.

#MaffFx #ForexSignals #{{ currency_pair.replace('/', '') }} #{{ direction }}
        """.strip()
        return Template(template_str)
    
    def _create_update_template(self) -> Template:
        """Create signal update message template."""
        template_str = """
📢 **SIGNAL UPDATE** - {{ currency_pair }}

{% if status == 'HIT_TP' %}
🎉 **TARGET HIT!** 🎉
✅ Take Profit reached at {{ actual_exit }}
💰 Pips Gained: +{{ pips_gained }}
{% elif status == 'HIT_SL' %}
⚠️ **STOP LOSS HIT**
🛑 Signal closed at {{ actual_exit }}
📉 Pips Lost: {{ pips_gained }}
{% elif status == 'EXPIRED' %}
⏰ **SIGNAL EXPIRED**
🔄 Signal closed without execution
{% endif %}

Signal ID: #{{ signal_id }}
Duration: {{ duration }}

#MaffFx #SignalUpdate #{{ currency_pair.replace('/', '') }}
        """.strip()
        return Template(template_str)
    
    def _create_disclaimer_template(self) -> Template:
        """Create disclaimer message template."""
        template_str = """
⚠️ **IMPORTANT DISCLAIMER** ⚠️

📋 **Risk Warning:**
• Forex trading involves substantial risk of loss
• Past performance is not indicative of future results
• Never trade with money you cannot afford to lose
• Always use proper risk management

📚 **Educational Purpose:**
• These signals are for educational purposes only
• Not financial advice - do your own research
• Consider your risk tolerance before trading

💼 **Professional Guidance:**
• Consult with a financial advisor if needed
• Start with demo accounts to practice
• Use proper position sizing

🔒 **MaffFx Commitment:**
• Transparent performance tracking
• Professional analysis and research
• Continuous improvement of strategies

#MaffFx #RiskWarning #ForexEducation #TradingDisclaimer
        """.strip()
        return Template(template_str)
    
    def format_signal(self, signal: Signal) -> str:
        """Format a trading signal for Telegram posting."""
        try:
            # Calculate risk-reward ratio
            if signal.direction.upper() == 'BUY':
                risk = signal.entry_point - signal.stop_loss
                reward = signal.take_profit - signal.entry_point
            else:
                risk = signal.stop_loss - signal.entry_point
                reward = signal.entry_point - signal.take_profit
            
            risk_reward = round(reward / risk, 1) if risk > 0 else signal.risk_reward_ratio
            
            # Prepare template variables
            template_vars = {
                'direction': signal.direction.upper(),
                'currency_pair': signal.currency_pair,
                'timeframe': signal.timeframe,
                'confidence_level': signal.confidence_level.value,
                'entry_point': f"{signal.entry_point:.5f}",
                'stop_loss': f"{signal.stop_loss:.5f}",
                'take_profit': f"{signal.take_profit:.5f}",
                'risk_reward_ratio': risk_reward,
                'market_session': signal.market_session or 'Multi-Session',
                'rationale': signal.rationale or 'Based on technical analysis and market conditions',
                'indicators': signal.indicators or {},
                'emoji_direction': self.EMOJI_MAP.get(signal.direction.upper(), '📈'),
                'emoji_confidence': self.EMOJI_MAP.get(signal.confidence_level.value, '💡'),
                'emoji_entry': self.EMOJI_MAP['entry'],
                'emoji_stop_loss': self.EMOJI_MAP['stop_loss'],
                'emoji_take_profit': self.EMOJI_MAP['take_profit'],
            }
            
            return self.signal_template.render(**template_vars)
            
        except Exception as e:
            raise ValueError(f"Error formatting signal: {e}")
    
    def format_signal_update(self, signal: Signal, duration: str = "") -> str:
        """Format a signal update message."""
        try:
            template_vars = {
                'currency_pair': signal.currency_pair,
                'status': signal.status.value.upper(),
                'actual_exit': f"{signal.actual_exit:.5f}" if signal.actual_exit else "N/A",
                'pips_gained': abs(signal.pips_gained) if signal.pips_gained else 0,
                'signal_id': signal.signal_id,
                'duration': duration or "N/A"
            }
            
            return self.update_template.render(**template_vars)
            
        except Exception as e:
            raise ValueError(f"Error formatting signal update: {e}")
    
    def format_disclaimer(self) -> str:
        """Format disclaimer message."""
        return self.disclaimer_template.render()
    
    def format_daily_summary(self, signals: list, performance_stats: Dict[str, Any]) -> str:
        """Format daily performance summary."""
        template_str = """
📊 **MAFFX DAILY SUMMARY** 📊
📅 {{ date }}

🎯 **Today's Signals:** {{ total_signals }}
✅ **Successful:** {{ successful }} ({{ win_rate }}%)
❌ **Failed:** {{ failed }}
⏳ **Pending:** {{ pending }}

💰 **Performance:**
• Total Pips: {{ total_pips }}
• Avg R:R Ratio: 1:{{ avg_ratio }}
• Best Signal: {{ best_pair }} (+{{ best_pips }} pips)

📈 **Weekly Stats:**
• Win Rate: {{ weekly_win_rate }}%
• Total Pips This Week: {{ weekly_pips }}

#MaffFx #DailySummary #ForexPerformance
        """.strip()
        
        template = Template(template_str)
        return template.render(**performance_stats)
    
    def format_subscription_reminder(self, user_name: str, days_left: int) -> str:
        """Format subscription reminder message."""
        if days_left <= 0:
            template_str = """
⚠️ **SUBSCRIPTION EXPIRED** ⚠️

Hi {{ user_name }},

Your MaffFx premium subscription has expired. 

🔄 **Renew Now to Continue Receiving:**
• Premium forex signals
• Detailed market analysis
• Priority support
• Advanced strategies

💳 **Subscription Plans:**
• Monthly: $29.99
• Quarterly: $79.99 (Save 33%)
• Annual: $299.99 (Save 58%)

Click here to renew: /subscribe

#MaffFx #Renewal #PremiumSignals
            """.strip()
        else:
            template_str = """
⏰ **SUBSCRIPTION REMINDER** ⏰

Hi {{ user_name }},

Your MaffFx premium subscription expires in {{ days_left }} day{% if days_left != 1 %}s{% endif %}.

🔄 **Renew now to avoid interruption:**
• Continue receiving premium signals
• Maintain access to exclusive content
• Keep your trading edge

💳 **Renew Your Subscription:**
Click here: /subscribe

#MaffFx #Renewal #PremiumSignals
            """.strip()
        
        template = Template(template_str)
        return template.render(user_name=user_name, days_left=days_left)


# Global formatter instance
signal_formatter = SignalFormatter()
